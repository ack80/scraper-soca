import asyncio
import os

from webscraper.scrapers.systemsoca.exporters import ExportOrchestrator
from webscraper.scrapers.systemsoca.extractors import ContractExtractor
from webscraper.scrapers.systemsoca.schema import BaseTenant
from webscraper.scrapers.systemsoca.tenants.discovery import DiscoveryTenant
from webscraper.scrapers.systemsoca.tenants.worldclass import WorldclassTenant
from webscraper.shared.auth.form_auth import FormAuth
from webscraper.shared.browser_scraper import BrowserScraper
from webscraper.shared.config import settings
from webscraper.shared.ports import AuthPort, BrowserPort, ScraperResult

TENANTS: dict[str, type[BaseTenant]] = {
    "worldclass": WorldclassTenant,
    "discovery": DiscoveryTenant,
}


class SystemsocaScraper(BrowserScraper):
    name = "systemsoca"
    label = "Systemsoca — Gestión de Contratos"
    version = "1.0.0"

    def __init__(self, auth: AuthPort | None = None, browser: BrowserPort | None = None):
        super().__init__(auth=auth, browser=browser)
        self.tenant: BaseTenant | None = None
        self.extractor: ContractExtractor | None = None

    def _init_tenant(self, tenant_name: str) -> BaseTenant:
        cls = TENANTS.get(tenant_name)
        if not cls:
            raise ValueError(f"Tenant desconocido: {tenant_name}. Disponibles: {list(TENANTS.keys())}")
        self.tenant = cls()
        self.extractor = ContractExtractor(self.tenant)
        return self.tenant

    @property
    def _auth(self) -> AuthPort | None:
        if self.__dict__.get("_auth_override"):
            return self.__dict__["_auth_override"]
        return None

    @_auth.setter
    def _auth(self, value: AuthPort | None):
        self.__dict__["_auth_override"] = value

    async def _build_auth(self) -> AuthPort:
        t = self.tenant
        return FormAuth(
            base_url=t.base_url,
            email_sel=t.selectors["email"],
            password_sel=t.selectors["password"],
            submit_sel=t.selectors["submit"],
            logged_indicator=t.selectors["contrato_link"],
        )

    async def _login(self, page) -> bool:
        auth = await self._build_auth()
        return await auth.login(page, {"email": self.tenant.email, "password": self.tenant.password})

    async def _run_tenant(self, tenant_name: str, output_dir: str = "output",
                          estado_filter: str = "", sede_filter: str = "",
                          limit: int = 0) -> ScraperResult | None:
        tenant = self._init_tenant(tenant_name)
        extractor = self.extractor
        orchestrator = ExportOrchestrator(output_dir=os.path.join(output_dir, "agencias", tenant.name))

        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=os.path.join(settings.profile_dir, f"systemsoca_{tenant.name}"),
                headless=settings.playwright_headless,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
                viewport={"width": 1366, "height": 768},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()

            ok = await self._login(page)
            if not ok:
                await ctx.close()
                return None

            estados = [estado_filter] if estado_filter else tenant.estados
            sedes = [sede_filter] if sede_filter else tenant.sedes

            all_data = []
            for estado in estados:
                for sede in sedes:
                    print(f"  Procesando {tenant.name} / {sede} / {estado}...")
                    ok = await self._apply_filters(page, tenant, sede, estado)
                    if not ok:
                        continue

                    urls, total_pag = await self._collect_urls(page, tenant)
                    if not urls:
                        print(f"    Sin contratos para {sede} / {estado}")
                        continue

                    contratos = await self._extract_contracts(page, ctx, urls, estado, sede, extractor, limit)
                    all_data.extend(contratos)
                    orchestrator.export_site_reports(tenant.name, contratos)

            await ctx.close()

        if not all_data:
            return ScraperResult(source=f"systemsoca/{tenant.name}", data=[], files=[], raw=None)

        return ScraperResult(source=f"systemsoca/{tenant.name}", data=all_data, files=[], raw=None)

    async def _apply_filters(self, page, tenant: BaseTenant, sede: str, estado: str) -> bool:
        try:
            await page.goto(f"{tenant.base_url}/contratos", wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(3)
        except Exception:
            return False

        sel = tenant.selectors
        if await page.locator(sel["sede"]).count() > 0:
            try:
                await page.select_option(sel["sede"], label=sede)
                await asyncio.sleep(0.5)
            except Exception:
                pass

        for key, valor in [("fecha_inicial", tenant.fecha_inicial), ("fecha_final", tenant.fecha_final)]:
            s = sel[key]
            await page.evaluate(f"""() => {{
                const el = document.querySelector('{s}');
                if (el) {{
                    el.value = '{valor}';
                    el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            }}""")
            await asyncio.sleep(0.3)

        if await page.locator(sel["estado"]).count() > 0:
            try:
                await page.select_option(sel["estado"], label=estado)
                await asyncio.sleep(0.5)
            except Exception:
                pass

        buscar_sel = sel.get("buscar", 'button:has-text("Buscar")')
        for locator_expr in [buscar_sel, 'button:has-text("Buscar")', 'button[type="submit"]']:
            btn = page.locator(locator_expr)
            if await btn.count() > 0:
                await btn.first.click()
                break

        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
            await page.wait_for_selector(sel["contrato_link"], timeout=10000)
        except Exception:
            pass

        await asyncio.sleep(1)
        enlaces = await page.locator(sel["contrato_link"]).all()
        print(f"    {len(enlaces)} contratos en página 1")
        return True

    async def _collect_urls(self, page, tenant: BaseTenant) -> tuple[list[str], int]:
        urls: list[str] = []
        total_pag = 0
        sel = tenant.selectors
        pagina = 1

        while True:
            enlaces = await page.locator(sel["contrato_link"]).all()
            for el in enlaces:
                try:
                    href = await el.get_attribute("href")
                    if not href:
                        continue
                    url = href if href.startswith("http") else f"{tenant.base_url}{href}"
                    if url not in urls:
                        urls.append(url)
                except Exception:
                    continue

            siguiente = page.locator('ul.pagination li:not(.disabled) a[rel="next"]')
            if await siguiente.count() == 0:
                break

            next_href = await siguiente.first.get_attribute("href")
            if not next_href:
                break

            await page.goto(next_href, wait_until="domcontentloaded")
            try:
                await page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                pass
            await asyncio.sleep(1.5)
            pagina += 1

        return urls, pagina

    async def _extract_contracts(self, page, ctx, urls: list[str],
                                  estado: str, sede: str,
                                  extractor: ContractExtractor,
                                  limit: int) -> list[dict]:
        contratos = []
        for i, url in enumerate(urls):
            if limit and i >= limit:
                break
            try:
                p = await ctx.new_page()
                await p.goto(url, wait_until="domcontentloaded")
                await asyncio.sleep(2)
                datos = await extractor.extract(p, url, estado, sede)
                if datos:
                    contratos.append(datos)
                await p.close()
            except Exception:
                continue
            if (i + 1) % 10 == 0:
                print(f"    {i + 1}/{len(urls)} contratos extraídos")
        return contratos

    async def validate(self) -> bool:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        keys = ["WORLDCLASS_EMAIL", "WORLDCLASS_PASSWORD", "DISCOVERY_EMAIL", "DISCOVERY_PASSWORD"]
        for key in keys:
            if not os.environ.get(key, ""):
                print(f"  ⚠ Falta {key} en .env (opcional si no usas ese tenant)")
        return True

    async def search(self, params: dict) -> ScraperResult | None:
        tenant = params.get("tenant", "")
        if not tenant:
            print("  ✗ Se requiere parámetro 'tenant' (worldclass | discovery)")
            return None
        return await self._run_tenant(
            tenant_name=tenant,
            output_dir=params.get("output_dir", "output"),
            estado_filter=params.get("estado", ""),
            sede_filter=params.get("sede", ""),
            limit=params.get("limit", 0),
        )


    async def close(self) -> None:
        pass


# Registrar scraper
from webscraper.scrapers import register  # noqa: E402

register(SystemsocaScraper())
