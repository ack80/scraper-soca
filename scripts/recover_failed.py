"""Reprocesa contratos que fallaron por el bug NoneType en on_retry.

Lee las URLs fallidas del errors.log, filtra las que ya están en los CSV
existentes (por si alguna se recuperó) y lanza la extracción directa.

Uso:
    uv run python scripts/recover_failed.py
    uv run python scripts/recover_failed.py --log logs/worldclass/errors.log --mode worldclass
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def extract_failed_urls(log_path: str, pattern: str = 'NoneType') -> list[str]:
    """Extrae URLs de líneas de error que contengan el patrón dado."""
    urls = []
    try:
        with open(log_path, encoding='utf-8') as fh:
            for line in fh:
                if pattern in line and 'extract_failed' in line:
                    m = re.search(r'url=([^\s|]+)', line)
                    if m:
                        urls.append(m.group(1).strip())
    except FileNotFoundError:
        print(f'[ERROR] Log no encontrado: {log_path}')
    return list(dict.fromkeys(urls))  # deduplicar manteniendo orden


def load_extracted_numbers(output_dir: str) -> set[str]:
    """Lee todos los CSV y devuelve el set de Numero_Contrato ya extraídos."""
    numbers: set[str] = set()
    for fpath in Path(output_dir).rglob('*.csv'):
        if any(x in fpath.name for x in ('index', 'partial')):
            continue
        try:
            with open(fpath, encoding='utf-8-sig', newline='') as fh:
                reader = csv.DictReader(fh)
                if reader.fieldnames and 'Numero_Contrato' in reader.fieldnames:
                    for row in reader:
                        n = (row.get('Numero_Contrato') or '').strip()
                        if n:
                            numbers.add(n.upper())
        except Exception:
            pass
    return numbers


async def recover(
    failed_urls: list[str],
    mode: str,
    output_dir: str,
    log_dir: str,
    estado: str,
    sede: str,
) -> None:
    from worldclass_scraper.config import (
        EMAIL, PASSWORD, HEADLESS, TIMING_FACTOR,
        PAGE_NAVIGATION_TIMEOUT, PAGE_ACTION_TIMEOUT,
        SITIOS,
    )
    from worldclass_scraper.modules.browser import AsyncBrowserManager
    from worldclass_scraper.modules.auth import AsyncAuthManager
    from worldclass_scraper.modules.extractors import ContractExtractor
    from worldclass_scraper.modules.exporters import ExcelExporter, ExportOrchestrator
    from worldclass_scraper.modules.logging import ScraperLogger

    sitio_cfg = next((s for s in SITIOS if s['nombre'] == mode), None)
    if not sitio_cfg:
        print(f'[ERROR] Sitio {mode} no encontrado en config')
        return

    base_url  = sitio_cfg['base_url']
    effective_sede  = sede or sitio_cfg['filtros'].get('sede', '')
    effective_estado = estado or 'DESCONOCIDO'

    logger   = ScraperLogger(log_dir)
    exporter = ExcelExporter(output_dir)
    orch     = ExportOrchestrator(exporter, output_dir, logger=logger)
    extractor = ContractExtractor(output_dir)

    browser = AsyncBrowserManager(
        headless=HEADLESS,
        navigation_timeout=PAGE_NAVIGATION_TIMEOUT,
        action_timeout=PAGE_ACTION_TIMEOUT,
    )
    await browser.start()

    storage_path = os.path.join(output_dir, 'auth_session.json')
    auth = AsyncAuthManager(browser, storage_path=storage_path)
    try:
        await auth.load_session()
    except Exception:
        pass

    page = await browser.new_page()

    ok = await auth.ensure_authenticated(page, EMAIL, PASSWORD, base_url, output_dir=output_dir)
    if not ok:
        print('[ERROR] No se pudo autenticar')
        await browser.close()
        return
    print('[INFO] Autenticado')

    results = []
    ok_count = 0
    fail_count = 0

    for i, url in enumerate(failed_urls, 1):
        print(f'  [{i}/{len(failed_urls)}] {url}')
        try:
            detail_page = await browser.new_page()
            try:
                await detail_page.goto(url, timeout=PAGE_NAVIGATION_TIMEOUT, wait_until='domcontentloaded')
                try:
                    await detail_page.wait_for_load_state('networkidle', timeout=15000)
                except Exception:
                    pass
                detail = await extractor.extract(detail_page, url, effective_estado, effective_sede)
                if detail:
                    detail['sitio'] = mode
                    results.append(detail)
                    ok_count += 1
                    num = detail.get('Numero_Contrato', url.split('/')[-1])
                    print(f'    ✅ {num}')
                else:
                    fail_count += 1
                    print(f'    ⚠️  Sin datos')
            finally:
                await detail_page.close()
        except Exception as exc:
            fail_count += 1
            print(f'    ❌ {exc}')
            logger.error(f'recover_failed | url={url} | mensaje={exc}')

    await browser.close()

    if results:
        from datetime import datetime
        from worldclass_scraper.modules.utils import slugify

        sede_slug   = slugify(effective_sede)
        estado_slug = slugify(effective_estado)
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        reports_dir = os.path.join(output_dir, mode, sede_slug, 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        csv_path = os.path.join(reports_dir, f'recovery_{estado_slug}_{ts}.csv')

        import pandas as pd
        pd.DataFrame(results).to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f'\n✅ Recovery guardado: {csv_path}')
        print(f'   Recuperados: {ok_count} | Fallidos: {fail_count}')
        logger.summary(f'recovery_complete | recuperados={ok_count} | fallidos={fail_count} | archivo={csv_path}')
    else:
        print(f'\n⚠️  No se recuperó ningún contrato. Fallidos: {fail_count}')


def main():
    parser = argparse.ArgumentParser(description='Reprocesa contratos fallidos')
    parser.add_argument('--log',        default='logs/worldclass/errors.log')
    parser.add_argument('--pattern',    default='NoneType',
                        help='Patrón de error a buscar en el log (default: NoneType)')
    parser.add_argument('--mode',       default='worldclass')
    parser.add_argument('--output-dir', default='output/worldclass')
    parser.add_argument('--log-dir',    default='logs/worldclass')
    parser.add_argument('--estado',     default='')
    parser.add_argument('--sede',       default='')
    args = parser.parse_args()

    failed = extract_failed_urls(args.log, args.pattern)
    if not failed:
        print(f'No se encontraron URLs fallidas con patrón "{args.pattern}" en {args.log}')
        return

    # filtrar los que ya se extrajeron exitosamente en esta sesión
    already = load_extracted_numbers(args.output_dir)
    pending = [u for u in failed if u.rstrip('/').split('/')[-1].upper() not in already]

    print(f'URLs fallidas    : {len(failed)}')
    print(f'Ya recuperadas   : {len(failed) - len(pending)}')
    print(f'Pendientes       : {len(pending)}')

    if not pending:
        print('¡Todo ya recuperado!')
        return

    asyncio.run(recover(
        failed_urls=pending,
        mode=args.mode,
        output_dir=args.output_dir,
        log_dir=args.log_dir,
        estado=args.estado,
        sede=args.sede,
    ))


if __name__ == '__main__':
    main()
