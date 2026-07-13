"""Inspecciona una página de contrato para diagnosticar extracción vacía.

Detecta automáticamente worldclass vs discovery desde la URL.

Uso:
    uv run python scripts/debug_contract.py --url https://worldclass.systemsoca.com/vercontrato/3636
    uv run python scripts/debug_contract.py --url https://discovery.systemsoca.com/vercontrato/87 --estado CASH --sede "DC - MORERIA"
"""
import asyncio
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def detect_site(url: str):
    """Detecta el schema correcto desde la URL del contrato."""
    from worldclass_scraper.schemas import REGISTRY
    for name, schema in REGISTRY.items():
        if name in url:
            return schema
    # fallback al primero registrado
    return list(REGISTRY.values())[0]


async def inspect(url: str, estado: str, sede: str) -> None:
    from worldclass_scraper.config import PAGE_NAVIGATION_TIMEOUT, PAGE_ACTION_TIMEOUT, HEADLESS
    from worldclass_scraper.modules.browser import AsyncBrowserManager
    from worldclass_scraper.modules.auth import AsyncAuthManager
    from worldclass_scraper.modules.extractors import ContractExtractor

    schema     = detect_site(url)
    base_url   = schema.base_url
    email      = schema.email
    password   = schema.password
    output_dir = f'output/{schema.name}'
    session    = f'{output_dir}/auth_session.json'

    print(f'Modo detectado : {schema.name}')
    print(f'Base URL       : {base_url}')
    print(f'Email          : {email}')

    browser = AsyncBrowserManager(
        headless=HEADLESS,
        navigation_timeout=PAGE_NAVIGATION_TIMEOUT,
        action_timeout=PAGE_ACTION_TIMEOUT,
    )
    await browser.start()

    auth = AsyncAuthManager(browser, storage_path=session)
    try:
        await auth.load_session()
    except Exception as e:
        print(f'Error cargando sesión: {e}')

    page = await browser.new_page()

    ok = await auth.ensure_authenticated(
        page, email, password, base_url,
        output_dir=output_dir,
    )
    if not ok:
        print('[ERROR] No se pudo autenticar')
        await browser.close()
        return
    print('Autenticado ✓')

    print(f'\nNavegando a: {url}')
    await page.goto(url, wait_until='domcontentloaded')
    try:
        await page.wait_for_load_state('networkidle', timeout=15000)
    except Exception:
        pass

    current_url = page.url
    title       = await page.title()
    body        = (await page.locator('body').text_content()) or ''

    print(f'URL final  : {current_url}')
    print(f'Título     : {title}')
    print(f'Body(300)  : {body[:300].strip()}')
    print()

    # inputs con placeholder
    inputs = await page.locator('input[placeholder]').all()
    print(f'Inputs con placeholder: {len(inputs)}')
    for inp in inputs[:10]:
        ph  = await inp.get_attribute('placeholder')
        val = await inp.input_value()
        print(f'  [{ph}] = {repr(val)}')

    # card-header
    headers = await page.locator('.card-header').all()
    print(f'\nCard headers: {len(headers)}')
    for h in headers[:3]:
        txt = await h.text_content()
        print(f'  {txt[:80].strip()}')

    # intentar extracción real
    print('\n--- Extracción con ContractExtractor ---')
    extractor = ContractExtractor(schema, output_dir, debug=False)
    detail = await extractor.extract(page, url, estado, sede)
    if detail:
        for k, v in detail.items():
            if v:  # solo mostrar campos con valor
                print(f'  {k:<35}: {repr(v)}')
        empty = [k for k, v in detail.items() if not v]
        if empty:
            print(f'\n  Campos vacíos: {empty}')
    else:
        print('  → detail = None (página no reconocida)')
        import os
        html_path = f'{output_dir}/debug/debug_contract_{url.split("/")[-1]}.html'
        os.makedirs(f'{output_dir}/debug', exist_ok=True)
        with open(html_path, 'w', encoding='utf-8') as fh:
            fh.write(await page.content())
        print(f'  → HTML guardado en {html_path}')

    await browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url',    required=True,
                        help='URL del contrato a inspeccionar')
    parser.add_argument('--estado', default='CASH')
    parser.add_argument('--sede',   default='')
    args = parser.parse_args()
    asyncio.run(inspect(args.url, args.estado, args.sede))


if __name__ == '__main__':
    main()
