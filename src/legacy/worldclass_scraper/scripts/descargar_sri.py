"""Descarga masiva de PDFs (RIDE) del portal SRI.

Uso:
    python -m worldclass_scraper.scripts.descargar_sri --empresa rapivisa --ano 2026 --mes 6 --tipo 1
    python -m worldclass_scraper.scripts.descargar_sri --empresa rapivisa --init

Flags:
    --empresa   Nombre de la empresa (según .env: {EMPRESA}_SRI_RUC)
    --init      Inicializa el perfil Chrome (login + warm up, sin descarga)
    --perfil    Ruta al perfil persistente de Chrome (default: ~/.sri-scraper/{empresa})
    --ano       Año del período (default: 2024)
    --mes       Mes del período (default: 6)
    --dia       Día (default: Todos)
    --tipo      Tipo comprobante: 1=Factura, 6=Comprobante de Retención,
                5=Nota de Crédito, 4=Nota de Débito, 2=Guía de Remisión
    --output    Directorio base (default: output/sri/comprobantes)

Las credenciales se leen de .env con el formato {EMPRESA}_SRI_RUC / {EMPRESA}_SRI_PASSWORD.
"""

import argparse
import asyncio
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

try:
    from dotenv import load_dotenv
    load_dotenv('.env')
except ImportError:
    pass

from playwright.async_api import async_playwright

# ── imports compartidos del scraper ─────────────────────────────────────────
from worldclass_scraper.modules.progress import TimeEstimator, ProgressRenderer
from worldclass_scraper.modules.utils import (
    RESET, BOLD, GREEN, YELLOW, CYAN, RED,
    SYM_OK, SYM_ERR, SYM_ARROW, SYM_FLAG, SYM_CHART, SYM_SAVE,
)
from worldclass_scraper.schemas.sri import SriSchema, TIPOS_COMPROBANTE

# ── parser ──────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description='Descargar PDFs (RIDE) del SRI')
    p.add_argument('--empresa', default='',
                   help='Nombre de empresa (según .env: {EMPRESA}_SRI_RUC)')
    p.add_argument('--init', action='store_true',
                   help='Inicializar perfil Chrome (login + warm up)')
    p.add_argument('--perfil', default=None,
                   help='Ruta al perfil Chrome (default: ~/.sri-scraper/{empresa})')
    p.add_argument('--ano', default='2024', help='Año del período')
    p.add_argument('--mes', default='6', help='Mes del período')
    p.add_argument('--dia', default='Todos', help='Día (1-31 o "Todos" para el mes completo)')
    tipos_help = ', '.join(f'{t.valor}={t.label}' for t in TIPOS_COMPROBANTE)
    p.add_argument('--tipo', default='1', choices=[t.valor for t in TIPOS_COMPROBANTE],
                   help=f'Tipo de comprobante ({tipos_help})')
    default_output = os.environ.get('SRI_OUTPUT_DIR', 'output/sri/comprobantes')
    p.add_argument('--output', default=default_output,
                   help='Directorio base de descarga')
    p.add_argument('--print', action='store_true',
                   help='Imprimir los PDFs después de descargarlos')
    return p


# ── helpers ─────────────────────────────────────────────────────────────────

def _label_tipo(valor: str) -> str:
    for t in TIPOS_COMPROBANTE:
        if t.valor == valor:
            return t.label
    return f'Tipo-{valor}'


def _carpeta_tipo(valor: str) -> str:
    for t in TIPOS_COMPROBANTE:
        if t.valor == valor:
            return t.carpeta
    return f'Tipo{valor}'


def _normalize(valor: str) -> str:
    """Limpia un valor de celda para filename."""
    return valor.replace('/', '-').replace(' ', '_').replace(':', '-')[:60]


# ── extractor ───────────────────────────────────────────────────────────────

class SriPdfDownloader:
    """Orquesta login, consulta y descarga de PDFs del SRI."""

    def __init__(self, schema: SriSchema, ruc: str, password: str,
                 ano: str, mes: str, dia: str, tipo: str,
                 output_base: str):
        self.schema = schema
        self.ruc = ruc
        self.password = password
        self.ano = ano
        self.mes = str(int(mes))  # sin zero-padding (SRI usa '7' no '07')
        self.dia = 'Todos' if dia.lower() == 'todos' else str(int(dia))
        self.tipo = tipo
        self.tipo_label = _label_tipo(tipo)
        self.tipo_carpeta = _carpeta_tipo(tipo)
        self.output_base = output_base
        self.page = None

        self.periodo_str = f'{self.ano}-{str(int(mes)).zfill(2)}'
        self.output_dir = os.path.join(
            output_base, self.ruc, self.tipo_carpeta, self.periodo_str
        )

        self.descargados: List[dict] = []

    # ── login ───────────────────────────────────────────────────────────────

    async def login(self, page) -> bool:
        """Autentica en Keycloak vía SPA Angular."""
        print(f'\n  {SYM_ARROW} Autenticando...')
        await page.goto(self.schema.login_url, wait_until='domcontentloaded')
        await page.wait_for_load_state('networkidle', timeout=30000)
        await asyncio.sleep(2)

        if '/auth/' not in page.url:
            print(f'  {SYM_OK} Ya autenticado')
            return True

        await page.fill(self.schema.selector_ruc, self.ruc)
        await page.fill(self.schema.selector_password, self.password)
        await page.click(self.schema.selector_submit)

        for _ in range(20):
            await asyncio.sleep(1)
            if '/auth/' not in page.url and 'error=' not in page.url:
                print(f'  {SYM_OK} Autenticado')
                return True

        err = await page.evaluate(
            "() => document.querySelector('.kc-feedback-text')?.textContent"
        )
        print(f'  {SYM_ERR} Login fallido: {err or "desconocido"}')
        return False

    # ── navegación a comprobantes ───────────────────────────────────────────

    async def navegar_a_consulta(self, page, context) -> bool:
        """Navega desde perfil hasta el formulario de consulta JSF."""
        import re

        print(f'\n  {SYM_ARROW} Navegando a comprobantes recibidos...')

        # Intentar navegación vía tuportal-internet
        await page.goto(self.schema.navegacion_url, wait_until='domcontentloaded')
        await page.wait_for_load_state('networkidle', timeout=30000)
        await asyncio.sleep(6)

        # La app JSF puede abrirse en nueva pestaña
        for p2 in context.pages:
            if 'comprobantes' in p2.url and p2.url != page.url:
                page = p2
                await page.wait_for_load_state('networkidle', timeout=30000)
                await asyncio.sleep(2)
                break

        # Si no se encontró el formulario, intentar navegar directo a la URL del JSF
        if not await page.query_selector('#frmPrincipal'):
            jsf_url = (
                'https://srienlinea.sri.gob.ec/comprobantes-electronicos-internet/'
                'pages/consultas/recibidos/comprobantesRecibidos.jsf'
            )
            print(f'  {YELLOW}⚠ Redirección fallida, intentando directo a la app JSF...{RESET}')
            await page.goto(jsf_url, wait_until='domcontentloaded')
            await page.wait_for_load_state('networkidle', timeout=30000)
            await asyncio.sleep(4)

        if not await page.query_selector('#frmPrincipal'):
            url_actual = page.url[:100]
            print(f'  {SYM_ERR} No se encontró el formulario de consulta')
            print(f'  {YELLOW}  URL actual: {url_actual}{RESET}')
            print(f'  {YELLOW}  Eliminá el perfil y ejecutá --init de nuevo:{RESET}')
            print(f'  {YELLOW}    rm -rf ~/.sri-scraper/{self.ruc[:6]}...{RESET}')
            return False

        print(f'  {SYM_OK} Formulario de consulta listo')
        self.page = page
        return True

    # ── init (warm up perfil) ───────────────────────────────────────────────

    async def init_profile(self) -> bool:
        """Modo init: espera interacción del usuario para asentar el perfil."""
        print()
        print(f'  {CYAN}{"═" * 56}{RESET}')
        print(f'  {BOLD}   Inicialización de perfil Chrome{RESET}')
        print(f'  {CYAN}{"═" * 56}{RESET}')
        print(f'  El navegador está abierto en la página del SRI.')
        print(f'  ')
        print(f'  {SYM_ARROW} Mové el mouse, scrolleá y hacé click en la página')
        print(f'    para que Google te identifique como humano.')
        print(f'  ')
        print(f'  {SYM_ARROW} No es necesario llenar filtros ni buscar.')
        print(f'  ')
        print(f'  {SYM_FLAG} Cuando estés listo, presioná ENTER acá')
        print(f'    para cerrar el navegador y guardar el perfil.')
        print(f'  {CYAN}{"═" * 56}{RESET}')

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, input)

        print(f'  {SYM_OK} Perfil guardado en ~/.sri-scraper/{self.ruc}')
        return True

    # ── consulta ────────────────────────────────────────────────────────────

    async def consultar(self) -> Optional[List[str]]:
        """Llena filtros, ejecuta consulta y navega todas las páginas.
        Retorna lista de XML parciales (uno por página) o None."""
        page = self.page
        await page.select_option(self.schema.selector_ano, self.ano)
        await page.select_option(self.schema.selector_mes, self.mes)
        await page.select_option(self.schema.selector_dia, self.dia)
        await page.select_option(self.schema.selector_tipo, self.tipo)

        print(f'  {SYM_CHART} Consultando {self.tipo_label} de {self.periodo_str}...')

        for intento in range(1, 21):
            ajax_bodies = []
            pagina_actual = None

            async def _capture(resp, _seen=set()):
                nonlocal pagina_actual
                if '.jsf' in resp.url:
                    url_id = resp.url
                    if url_id in _seen:
                        return
                    _seen.add(url_id)
                    try:
                        body = await resp.text()
                        ct = resp.headers.get('content-type', '')
                        if 'partial' in ct or 'xml' in ct:
                            ajax_bodies.append(body)
                            m = __import__('re').search(
                                r'<input[^>]*name="frmPrincipal:tablaCompRecibidos_page"[^>]*value="(\d+)"',
                                body
                            )
                            if m:
                                pagina_actual = int(m.group(1))
                    except Exception:
                        pass

            page.on('response', _capture)

            # Obtener token de reCAPTCHA y setearlo en los textareas
            await page.evaluate('''async () => {
                try {
                    await new Promise(r => grecaptcha.enterprise.ready(r));
                    const token = await grecaptcha.enterprise.execute({action: 'consulta_cel_recibidos'});
                    document.querySelectorAll("textarea[name='g-recaptcha-response']").forEach(el => { el.value = token; });
                } catch(e) { console.error('recaptcha error', e); }
            }''')
            await asyncio.sleep(1)

            # click btnBuscar
            btn = page.locator(self.schema.selector_consultar)
            if await btn.count() == 0:
                print(f'  {SYM_ERR} Botón Consultar no encontrado')
                return None
            await btn.first.click()

            # esperar hasta 25s respuesta
            body = None
            for _ in range(25):
                await asyncio.sleep(1)
                for b in ajax_bodies:
                    if 'tablaCompRecibidos' in b or 'rich-datatable' in b:
                        body = b
                        break
                if body is not None:
                    break

            if not ajax_bodies:
                print(f'  {SYM_ERR} Sin respuesta del servidor')
                return None

            if body is None:
                body = ajax_bodies[0]

            # Verificar captcha
            if 'Captcha' in body:
                if intento == 1:
                    print(f'\n  {YELLOW}⚠ reCAPTCHA detectado{RESET}')
                    print(f'  {YELLOW}  En el navegador abierto, mové el mouse y scrolleá{RESET}')
                    print(f'  {YELLOW}  para validar que sos humano. Reintentando...{RESET}')
                print(f'  {SYM_ARROW} Reintento {intento}/20...')
                await asyncio.sleep(3)
                continue

            if 'No existen' in body:
                print(f'  {YELLOW}⚠ Sin resultados para este período{RESET}')
                return None

            if 'rich-datatable' not in body and 'tablaCompRecibidos' not in body:
                print(f'  {YELLOW}⚠ Respuesta inesperada ({len(body)} bytes), reintentando...')
                await asyncio.sleep(2)
                continue

            # páginas siguientes
            while True:
                sig = page.locator(self.schema.selector_siguiente)
                if await sig.count() == 0:
                    break
                pagina_actual = None
                await sig.click()
                await asyncio.sleep(4)
                if pagina_actual is None:
                    break

            total = len(ajax_bodies)
            print(f'  {SYM_OK} Datos recibidos ({total} página{"s" if total > 1 else ""})')
            return ajax_bodies

        print(f'  {SYM_ERR} No se pudo superar el reCAPTCHA después de 20 intentos')
        print(f'  {YELLOW}  Ejecutá con --init para asentar el perfil primero{RESET}')
        return None

    # ── extraer filas ───────────────────────────────────────────────────────

    def extraer_filas(self, html: str) -> List[dict]:
        """Parsea el HTML parcial de PrimeFaces y extrae las filas."""
        import re
        filas = []

        trs = re.findall(
            r'<tr[^>]*data-ri="(\d+)"[^>]*>(.*?)</tr>',
            html, re.DOTALL
        )

        for ri, contenido in trs:
            celdas = re.findall(
                r'<td[^>]*role="gridcell"[^>]*>.*?<div class="ui-dt-c">(.*?)</div>.*?</td>',
                contenido, re.DOTALL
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

            fila = {
                'nro':               int(ri) + 1,
                'emisor_ruc':        partes[0].strip(),
                'emisor_razon':      partes[-1].strip(),
                'tipo_serie':        txt(celdas[2]),
                'clave_acceso':      txt(celdas[3]),
                'fecha_autorizacion': txt(celdas[4]),
                'fecha_emision':     txt(celdas[5]),
                'valor_sin_iva':     txt(celdas[6]),
                'iva':               txt(celdas[7]),
                'total':             txt(celdas[8]),
                '_idx':              int(ri),
            }
            filas.append(fila)

        return filas

    # ── descargar PDFs ──────────────────────────────────────────────────────

    def _filename(self, fila: dict) -> str:
        nro = str(fila['nro']).zfill(2)
        periodo = self.periodo_str
        return f'{self.tipo_carpeta.lower()}-{periodo}-{nro}.pdf'

    async def descargar_pdfs(self, filas: List[dict]) -> None:
        """Descarga los PDFs de cada fila."""
        os.makedirs(self.output_dir, exist_ok=True)

        est = TimeEstimator(total=len(filas))
        est.start()
        est.print_panel(
            estado=f'{self.tipo_label} {self.periodo_str}',
            sede=self.ruc,
        )

        barra = ProgressRenderer()

        for i, fila in enumerate(filas):
            filename = self._filename(fila)
            path = os.path.join(self.output_dir, filename)

            if os.path.exists(path):
                print(f'  {SYM_OK} {filename} — ya existe, saltando')
                self.descargados.append({**fila, 'pdf_path': path})
                est.tick()
                continue

            selector = f'#frmPrincipal\\:tablaCompRecibidos\\:{fila["_idx"]}\\:lnkPdf'
            link = self.page.locator(selector)

            if await link.count() == 0:
                print(f'  {SYM_ERR} {filename} — link PDF no encontrado')
                est.tick()
                continue

            try:
                async with self.page.expect_download(timeout=30000) as di:
                    await link.click()
                dl = await di.value
                await dl.save_as(path)
                self.descargados.append({**fila, 'pdf_path': path})
                print(f'  {SYM_SAVE} {filename}')
            except Exception as e:
                print(f'  {SYM_ERR} {filename} — error: {e}')

            est.tick()

            # progreso cada 5
            if (i + 1) % 5 == 0:
                pct = min(100, int((i + 1) * 100 / len(filas)))
                bar = barra.render(i + 1, len(filas))
                print(f'  {SYM_CHART} {bar} {est.speed_str()} · {est.eta_full_str()}')

        # resumen final
        print()
        print(f'  {CYAN}{"─" * 50}{RESET}')
        print(f'  {GREEN}{SYM_FLAG} Completado:{RESET} {len(self.descargados)}/{len(filas)} PDFs '
              f'descargados en {est.elapsed_str()}')
        print(f'  {CYAN}  Velocidad media: {est.speed_str()}{RESET}')
        print(f'  {CYAN}  Destino: {self.output_dir}{RESET}')
        print(f'  {CYAN}{"─" * 50}{RESET}')

    # ── imprimir PDFs ────────────────────────────────────────────────────────

    def imprimir(self, printer: str = 'EPSON_L4260') -> None:
        if not self.descargados:
            return
        import subprocess
        print(f'  {SYM_ARROW} Imprimiendo {len(self.descargados)} PDFs en {printer}...')
        for d in self.descargados:
            path = d.get('pdf_path', '')
            if not path or not os.path.exists(path):
                continue
            r = subprocess.run(['lp', '-d', printer, path], capture_output=True, text=True)
            if r.returncode == 0:
                print(f'  {SYM_SAVE} {os.path.basename(path)} → impresión enviada')
            else:
                print(f'  {SYM_ERR} {os.path.basename(path)} — {r.stderr.strip()}')
        print(f'  {SYM_OK} Impresión completada')

    # ── exportar CSV de metadatos ───────────────────────────────────────────
    
    def exportar_csv(self) -> None:
        if not self.descargados:
            return
        csv_path = os.path.join(
            self.output_dir,
            f'{self.tipo_carpeta.lower()}-{self.periodo_str}.csv'
        )
        cols = ['nro', 'emisor_ruc', 'emisor_razon', 'tipo_serie',
                'clave_acceso', 'fecha_emision', 'total', 'pdf_path']
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for d in self.descargados:
                w.writerow({c: d.get(c, '') for c in cols})
        print(f'  {SYM_SAVE} CSV: {csv_path}')


# ── init mode ────────────────────────────────────────────────────────────────

async def run_init(empresa_nombre: str, ruc: str, password: str, perfil: str):
    """Modo init: login, navega a comprobantes y espera interacción manual."""
    print(f'\n{BOLD}{CYAN}SRI — Inicializar perfil Chrome{RESET}')
    print(f'  {CYAN}{"─" * 50}{RESET}')
    print(f'  Empresa : {empresa_nombre}')
    print(f'  RUC     : {ruc}')
    print(f'  Perfil  : {perfil}')
    print(f'  {CYAN}{"─" * 50}{RESET}')

    schema = SriSchema()
    downloader = SriPdfDownloader(
        schema=schema, ruc=ruc, password=password,
        ano='2024', mes='6', dia='Todos', tipo='1',
        output_base='output/sri/comprobantes',
    )

    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            user_data_dir=perfil,
            headless=False,
            args=['--no-sandbox', '--disable-blink-features=AutomationControlled'],
            viewport={'width': 1366, 'height': 768},
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()

        ok = await downloader.login(page)
        if not ok:
            await ctx.close()
            return False

        ok = await downloader.navegar_a_consulta(page, ctx)
        if not ok:
            await ctx.close()
            return False

        ok = await downloader.init_profile()
        await ctx.close()
        return ok


# ── main ─────────────────────────────────────────────────────────────────────

async def main():
    parser = build_parser()
    args = parser.parse_args()

    empresa = args.empresa.strip().upper() if args.empresa else ''
    if empresa:
        ruc = os.environ.get(f'{empresa}_SRI_RUC', '').strip()
        password = os.environ.get(f'{empresa}_SRI_PASSWORD', '').strip()
    else:
        ruc = os.environ.get('RUC', '').strip()
        password = os.environ.get('PASSWORD', '').strip()

    if not ruc or not password:
        print(f'{RED}Error: usa --empresa o define RUC/PASSWORD en .env{RESET}')
        sys.exit(1)

    empresa_nombre = args.empresa.strip() if args.empresa else 'default'
    perfil = args.perfil or str(Path.home() / '.sri-scraper' / empresa_nombre)

    # ── modo init ───────────────────────────────────────────────────────
    if args.init:
        ok = await run_init(empresa_nombre, ruc, password, perfil)
        if ok:
            print(f'\n{GREEN}✅ Perfil listo. Ya podés ejecutar descargas normalmente.{RESET}')
        else:
            sys.exit(1)
        return

    # ── modo descarga ───────────────────────────────────────────────────
    schema = SriSchema()
    downloader = SriPdfDownloader(
        schema=schema, ruc=ruc, password=password,
        ano=args.ano, mes=args.mes, dia=args.dia,
        tipo=args.tipo, output_base=args.output,
    )

    print(f'\n{BOLD}{CYAN}SRI — Descarga de PDFs (RIDE){RESET}')
    print(f'  {CYAN}{"─" * 50}{RESET}')
    print(f'  Empresa : {empresa_nombre}')
    print(f'  RUC     : {ruc}')
    print(f'  Período : {downloader.periodo_str}')
    print(f'  Tipo    : {downloader.tipo_label}')
    print(f'  Destino : {downloader.output_dir}')
    print(f'  Perfil  : {perfil}')
    print(f'  {CYAN}{"─" * 50}{RESET}')

    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            user_data_dir=perfil,
            headless=False,
            args=['--no-sandbox', '--disable-blink-features=AutomationControlled'],
            viewport={'width': 1366, 'height': 768},
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()

        ok = await downloader.login(page)
        if not ok:
            await ctx.close()
            sys.exit(1)

        ok = await downloader.navegar_a_consulta(page, ctx)
        if not ok:
            await ctx.close()
            sys.exit(1)

        respuestas = await downloader.consultar()
        if not respuestas:
            await ctx.close()
            sys.exit(0)

        filas = []
        for html in respuestas:
            filas.extend(downloader.extraer_filas(html))
        filas = list({f['clave_acceso']: f for f in filas}.values())  # dedup
        print(f'\n  {SYM_CHART} {len(filas)} comprobantes encontrados')
        for f in filas[:3]:
            print(f'    {f["nro"]}. {f["emisor_razon"][:40]} — ${f["total"]}')
        if len(filas) > 3:
            print(f'    ... y {len(filas) - 3} más')

        await downloader.descargar_pdfs(filas)
        downloader.exportar_csv()

        if args.print:
            downloader.imprimir()

        await ctx.close()

    print(f'\n{GREEN}✅ Listo. PDFs en {downloader.output_dir}{RESET}')


if __name__ == '__main__':
    asyncio.run(main())
