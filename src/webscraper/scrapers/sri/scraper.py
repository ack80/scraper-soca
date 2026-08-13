import asyncio
import contextlib
import csv
import json
import os
import re

from webscraper.scrapers.sri.schema import TIPOS_COMPROBANTE, SriSchema
from webscraper.shared.auth.keycloak import KeycloakAuth
from webscraper.shared.base_scraper import AbstractScraper
from webscraper.shared.config import settings
from webscraper.shared.ports import AuthPort, BrowserPort, ScraperResult


def clean_profile_state(profile_dir: str) -> None:
    """Evita el popup 'Restaurar página' marcando el perfil como cerrado limpiamente."""
    for rel in ["Default/Preferences", "Default/Secure Preferences"]:
        prefs_path = os.path.join(profile_dir, rel)
        if not os.path.exists(prefs_path):
            continue
        try:
            with open(prefs_path, encoding="utf-8") as f:
                prefs = json.load(f)
            prefs.setdefault("profile", {})["exit_type"] = "Normal"
            prefs["profile"]["exited_cleanly"] = True
            with open(prefs_path, "w", encoding="utf-8") as f:
                json.dump(prefs, f, indent=2)
        except (OSError, json.JSONDecodeError):
            pass

    default_dir = os.path.join(profile_dir, "Default")
    for name in ("Current Session", "Current Tabs", "Last Session", "Last Tabs"):
        path = os.path.join(default_dir, name)
        with contextlib.suppress(OSError):
            os.remove(path)

    sessions_dir = os.path.join(default_dir, "Sessions")
    if os.path.isdir(sessions_dir):
        for name in os.listdir(sessions_dir):
            with contextlib.suppress(OSError):
                os.remove(os.path.join(sessions_dir, name))


class SriScraper(AbstractScraper):
    name = "sri"
    label = "SRI Comprobantes Electrónicos"
    version = "2.0.0"

    def __init__(self, auth: AuthPort | None = None, browser: BrowserPort | None = None):
        super().__init__(auth=auth, browser=browser)
        self.schema = SriSchema()
        self._default_auth = KeycloakAuth(
            login_url=self.schema.login_url,
            selector_ruc=self.schema.selector_ruc,
            selector_password=self.schema.selector_password,
            selector_submit=self.schema.selector_submit,
        )
        self._page = None
        self._ctx = None
        self._playwright = None
        self._params: dict = {}
        self.ruc: str = ""
        self.password: str = ""

    # ── helpers ──────────────────────────────────────────────────────

    def _label_tipo(self, valor: str) -> str:
        for t in TIPOS_COMPROBANTE:
            if t.valor == valor:
                return t.label
        return f"Tipo-{valor}"

    def _carpeta_tipo(self, valor: str) -> str:
        for t in TIPOS_COMPROBANTE:
            if t.valor == valor:
                return t.carpeta
        return f"Tipo{valor}"

    def _extraer_filas(self, html: str) -> list[dict]:
        filas = []
        trs = re.findall(r'<tr[^>]*data-ri="(\d+)"[^>]*>(.*?)</tr>', html, re.DOTALL)
        for ri, contenido in trs:
            celdas = re.findall(
                r'<td[^>]*role="gridcell"[^>]*>.*?<div class="ui-dt-c">(.*?)</div>.*?</td>',
                contenido, re.DOTALL,
            )
            if len(celdas) < 11:
                continue

            def txt(h: str) -> str:
                h = re.sub(r'<br[^>]*>', ' | ', h)
                h = re.sub(r'<[^>]+>', '', h)
                h = h.replace('&nbsp;', ' ')
                h = re.sub(r'\s+', ' ', h)
                return h.strip()

            titular = txt(celdas[1])
            partes = titular.split('|')

            filas.append({
                'nro': int(ri) + 1,
                'emisor_ruc': partes[0].strip(),
                'emisor_razon': partes[-1].strip(),
                'tipo_serie': txt(celdas[2]),
                'clave_acceso': txt(celdas[3]),
                'fecha_autorizacion': txt(celdas[4]),
                'fecha_emision': txt(celdas[5]),
                'valor_sin_iva': txt(celdas[6]),
                'iva': txt(celdas[7]),
                'total': txt(celdas[8]),
                '_idx': int(ri),
            })
        return filas

    def _consolidar_filas(self, bodies: list[str]) -> list[dict]:
        """Une filas de varias páginas AJAX preservando el orden original del SRI."""
        table_bodies = [
            b for b in bodies
            if "data-ri=" in b and ("tablaCompRecibidos" in b or "rich-datatable" in b)
        ]
        all_filas: list[dict] = []
        page_size = 0
        for page_idx, html in enumerate(table_bodies):
            filas_page = self._extraer_filas(html)
            if not filas_page:
                continue
            if page_size == 0:
                page_size = len(filas_page)
            offset = page_idx * page_size
            for fila in filas_page:
                fila["_global_idx"] = offset + fila["_idx"]
                fila["nro"] = fila["_global_idx"] + 1
            all_filas.extend(filas_page)

        # deduplicar por clave_acceso conservando la primera aparición
        seen: dict[str, dict] = {}
        for fila in all_filas:
            key = fila["clave_acceso"]
            if key not in seen:
                seen[key] = fila

        # ordenar por índice global (orden original del SRI, no reordenar)
        unicos = sorted(seen.values(), key=lambda x: x.get("_global_idx", 0))
        for i, fila in enumerate(unicos, 1):
            fila["nro"] = i
        return unicos

    async def _paginar_resultados(self, page, ajax_bodies: list[str]) -> None:
        """Navega páginas siguientes hasta agotar resultados."""
        pagina = 1
        while True:
            sig = page.locator(self.schema.selector_siguiente)
            if await sig.count() == 0:
                break

            count_before = len(ajax_bodies)
            await sig.first.click()
            pagina += 1

            # esperar hasta 20s a que llegue una respuesta válida de tabla
            got_table = False
            for _ in range(20):
                await asyncio.sleep(1)
                nuevos = ajax_bodies[count_before:]
                if any(
                    ("tablaCompRecibidos" in b or "rich-datatable" in b) and "data-ri=" in b
                    for b in nuevos
                ):
                    got_table = True
                    break

            if not got_table:
                print(f"  ⚠ No llegó respuesta de tabla para página {pagina}, deteniendo paginación")
                break

            # pausa adicional para que el DOM termine de renderizar
            await asyncio.sleep(1.5)

            # verificar que el botón siguiente ahora está disabled (última página)
            sig_after = page.locator(self.schema.selector_siguiente)
            if await sig_after.count() == 0:
                break

    def _capturar_ajax(self, page) -> tuple[list[str], callable]:
        """Registra handler que acumula respuestas parciales de la tabla (sin dedup por URL)."""
        ajax_bodies: list[str] = []
        seen_bodies: set[str] = set()

        async def _capture(resp):
            if ".jsf" not in resp.url:
                return
            try:
                body = await resp.text()
            except Exception:
                return
            ct = resp.headers.get("content-type", "")
            if "partial" not in ct and "xml" not in ct:
                return
            if "tablaCompRecibidos" not in body and "rich-datatable" not in body:
                return
            if body in seen_bodies:
                return
            seen_bodies.add(body)
            ajax_bodies.append(body)

        page.on("response", _capture)
        return ajax_bodies, _capture

    # ── login ─────────────────────────────────────────────────────────

    async def _login(self, page) -> bool:
        auth = self._auth or self._default_auth
        return await auth.login(page, {"ruc": self.ruc, "password": self.password})

    # ── navegar ───────────────────────────────────────────────────────

    async def _navegar(self, page, context) -> bool:
        print("  → Navegando a comprobantes recibidos...")
        await page.goto(self.schema.navegacion_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=30000)
        await asyncio.sleep(6)

        for p2 in context.pages:
            if "comprobantes" in p2.url and p2.url != page.url:
                page = p2
                await page.wait_for_load_state("networkidle", timeout=30000)
                await asyncio.sleep(2)
                break

        if not await page.query_selector("#frmPrincipal"):
            print("  ⚠ Redirección fallida, intentando directo a JSF...")
            await page.goto(self.schema.jsf_url, wait_until="domcontentloaded")
            await page.wait_for_load_state("networkidle", timeout=30000)
            await asyncio.sleep(4)

        if not await page.query_selector("#frmPrincipal"):
            print("  ✗ No se encontró el formulario de consulta")
            return False

        print("  ✔ Formulario de consulta listo")
        self._page = page
        return True

    # ── consultar ─────────────────────────────────────────────────────

    async def _consultar(self, params: dict) -> list[dict] | None:
        page = self._page
        ano = params.get("ano", "2024")
        mes = str(int(params.get("mes", "6")))
        dia = params.get("dia", "Todos")
        tipo = params.get("tipo", "1")
        tipo_label = self._label_tipo(tipo)
        periodo = f"{ano}-{mes.zfill(2)}"

        await page.select_option(self.schema.selector_ano, ano)
        await page.select_option(self.schema.selector_mes, mes)
        await page.select_option(self.schema.selector_dia, dia)
        await page.select_option(self.schema.selector_tipo, tipo)

        print(f"  → Consultando {tipo_label} de {periodo}...")

        ajax_bodies, capture_handler = self._capturar_ajax(page)
        try:
            for intento in range(1, 21):
                ajax_bodies.clear()

                await page.evaluate("""async () => {
                    try {
                        await new Promise(r => grecaptcha.enterprise.ready(r));
                        const token = await grecaptcha.enterprise.execute(
                            {action: 'consulta_cel_recibidos'});
                        document.querySelectorAll("textarea[name='g-recaptcha-response']")
                            .forEach(el => { el.value = token; });
                    } catch(e) { console.error('recaptcha error', e); }
                }""")
                await asyncio.sleep(1)

                btn = page.locator(self.schema.selector_consultar)
                if await btn.count() == 0:
                    print("  ✗ Botón Consultar no encontrado")
                    return None
                await btn.first.click()

                body = None
                for _ in range(25):
                    await asyncio.sleep(1)
                    for b in ajax_bodies:
                        if "tablaCompRecibidos" in b or "rich-datatable" in b:
                            body = b
                            break
                    if body is not None:
                        break

                if not ajax_bodies:
                    print("  ✗ Sin respuesta del servidor")
                    return None
                if body is None:
                    body = ajax_bodies[0]

                if "Captcha" in body:
                    if intento == 1:
                        print("  ⚠ reCAPTCHA detectado, reintentando...")
                    print(f"    Intento {intento}/20...")
                    await asyncio.sleep(3)
                    continue

                if "No existen" in body:
                    print("  ⚠ Sin resultados para este período")
                    return []

                if "rich-datatable" not in body and "tablaCompRecibidos" not in body:
                    print("  ⚠ Respuesta inesperada, reintentando...")
                    await asyncio.sleep(2)
                    continue

                await self._paginar_resultados(page, ajax_bodies)
                unicos = self._consolidar_filas(ajax_bodies)
                paginas = len([
                    b for b in ajax_bodies
                    if "data-ri=" in b and ("tablaCompRecibidos" in b or "rich-datatable" in b)
                ])
                print(f"  ✔ {len(unicos)} comprobantes en {paginas} página(s)")
                return unicos

            print("  ✗ No se pudo superar el reCAPTCHA después de 20 intentos")
            return None
        finally:
            page.remove_listener("response", capture_handler)

    # ── AbstractScraper interface ─────────────────────────────────────

    async def validate(self) -> bool:
        import os
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass

        for key in ["SRI_RUC", "SRI_PASSWORD"]:
            val = os.environ.get(key)
            if not val:
                print(f"  ✗ Falta {key} en .env")
                return False
            if key == "SRI_RUC":
                self.ruc = val
            else:
                self.password = val
        return True

    async def search(self, params: dict) -> ScraperResult | None:
        if self._browser:
            page = await self._browser.page()
            ctx = await self._browser.context()
            return await self._search_with_ctx(params, page, ctx)

        from playwright.async_api import async_playwright

        profile_dir = os.path.join(
            settings.profile_dir,
            params.get("empresa", "default"),
        )
        clean_profile_state(profile_dir)
        self._playwright = await async_playwright().start()
        ctx = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=profile_dir,
            headless=settings.playwright_headless,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-session-crashed-bubble",
                "--disable-infobars",
            ],
            viewport={"width": 1366, "height": 768},
        )
        self._ctx = ctx
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        return await self._search_with_ctx(params, page, ctx)

    async def close(self) -> None:
        if getattr(self, "_ctx", None):
            await self._ctx.close()
            self._ctx = None
        if getattr(self, "_playwright", None):
            await self._playwright.stop()
            self._playwright = None

    async def _search_with_ctx(self, params: dict, page, ctx) -> ScraperResult | None:
        self._params = params
        ok = await self._login(page)
        if not ok:
            return None

        ok = await self._navegar(page, ctx)
        if not ok:
            return None

        filas = await self._consultar(params)

        if filas is None:
            return None

        return ScraperResult(
            source=self.name,
            data=filas,
            files=[],
            raw=None,
        )

    def _output_dir(self) -> str | None:
        if not (self._params.get("empresa")
                and self._params.get("ano")
                and self._params.get("mes")):
            return None
        empresa = self._params["empresa"]
        tipo = self._params.get("tipo", "1")
        ano = str(self._params["ano"])
        mes = str(int(self._params["mes"])).zfill(2)
        periodo = f"{ano}-{mes}"
        return os.path.join(self.schema.output_base, empresa, self._carpeta_tipo(tipo), periodo)

    async def download(self, items: list[dict]) -> list[str]:
        if not items or not self._page:
            return []

        out_dir = self._output_dir()
        if not out_dir:
            return []
        os.makedirs(out_dir, exist_ok=True)
        paths = []
        page = self._page

        primera = page.locator(self.schema.selector_primera)
        if await primera.count() > 0:
            await primera.first.click()
            await asyncio.sleep(2)

        pendientes = {fila["clave_acceso"]: fila for fila in items}

        for _ in range(50):
            visibles = await page.eval_on_selector_all(
                'tr[data-ri]',
                'els => els.map(e => Number(e.getAttribute("data-ri")))',
            )
            for clave, fila in list(pendientes.items()):
                if fila["_idx"] not in visibles:
                    continue
                pendientes.pop(clave, None)

                nro = str(fila["nro"]).zfill(2)
                filename = f"sri-{nro}.pdf"
                path = os.path.join(out_dir, filename)

                if os.path.exists(path):
                    paths.append(path)
                    fila["pdf_path"] = path
                    continue

                selector = f'#frmPrincipal\\:tablaCompRecibidos\\:{fila["_idx"]}\\:lnkPdf'
                link = page.locator(selector)
                if await link.count() == 0:
                    continue

                try:
                    async with page.expect_download(timeout=30000) as di:
                        await link.click()
                    dl = await di.value
                    await dl.save_as(path)
                    paths.append(path)
                    fila["pdf_path"] = path
                except Exception:
                    pendientes[clave] = fila
                    continue

            if not pendientes:
                break

            sig = page.locator(self.schema.selector_siguiente)
            if await sig.count() == 0:
                break
            await sig.first.click()
            await asyncio.sleep(3)

        if pendientes:
            print(f"  ⚠ {len(pendientes)} PDFs no descargados")

        return paths

    async def export(self, items: list[dict], fmt: str = "csv") -> str:
        if not items:
            return ""

        out_dir = self._output_dir()
        if not out_dir:
            return ""
        os.makedirs(out_dir, exist_ok=True)
        csv_path = os.path.join(out_dir, "resultados.csv")

        cols = ["nro", "emisor_ruc", "emisor_razon", "tipo_serie",
                "clave_acceso", "fecha_emision", "total", "pdf_path"]

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for d in items:
                w.writerow({c: d.get(c, "") for c in cols})

        return csv_path


# Registrar scraper
from webscraper.scrapers import register  # noqa: E402

register(SriScraper())
