"""Inspecciona una página de contrato para diagnosticar por qué el extractor devuelve None.

Uso:
    uv run python scripts/debug_contract.py --url https://worldclass.systemsoca.com/vercontrato/3636
"""
import asyncio
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


async def inspect(url: str, estado: str, sede: str) -> None:
    from worldclass_scraper.config import (
        PAGE_NAVIGATION_TIMEOUT, PAGE_ACTION_TIMEOUT, HEADLESS
    )
    from worldclass_scraper.modules.browser import AsyncBrowserManager
    from worldclass_scraper.modules.auth import AsyncAuthManager
    from worldclass_scraper.modules.extractors import ContractExtractor

    browser = AsyncBrowserManager(
        headless=HEADLESS,
        navigation_timeout=PAGE_NAVIGATION_TIMEOUT,
        action_timeout=PAGE_ACTION_TIMEOUT,
    )
    await browser.start()

    auth = AsyncAuthManager(browser, storage_path='output/worldclass/auth_session.json')
    try:
        await auth.load_session()
    except Exception as e:
        print(f'Error cargando sesión: {e}')

    page = await browser.new_page()

    from worldclass_scraper.config import EMAIL, PASSWORD
    ok = await auth.ensure_authenticated(
        page, EMAIL, PASSWORD, 'https://worldclass.systemsoca.com',
        output_dir='output/worldclass'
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
    for inp in inputs[:8]:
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
    extractor = ContractExtractor('output/worldclass', debug=False)
    detail = await extractor.extract(page, url, estado, sede)
    if detail:
        for k, v in detail.items():
            print(f'  {k:<35}: {repr(v)}')
    else:
        print('  → detail = None')
        # guardar HTML para inspección manual
        html_path = 'output/debug/debug_recover_contract.html'
        import os
        os.makedirs('output/debug', exist_ok=True)
        with open(html_path, 'w', encoding='utf-8') as fh:
            fh.write(await page.content())
        print(f'  → HTML guardado en {html_path}')

    await browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url',    default='https://worldclass.systemsoca.com/vercontrato/3636')
    parser.add_argument('--estado', default='CERO')
    parser.add_argument('--sede',   default='WCG - GUAYAQUIL')
    args = parser.parse_args()
    asyncio.run(inspect(args.url, args.estado, args.sede))


if __name__ == '__main__':
    main()
