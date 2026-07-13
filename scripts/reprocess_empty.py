"""Re-extrae contratos con campos críticos vacíos en los CSV existentes.

Detecta filas donde alguno de los campos obligatorios está vacío pero
Numero_Contrato y url existen, re-extrae y actualiza el CSV in-place.

Uso:
    uv run python scripts/reprocess_empty.py              # ambos sitios
    uv run python scripts/reprocess_empty.py --mode worldclass
    uv run python scripts/reprocess_empty.py --mode discovery
    uv run python scripts/reprocess_empty.py --dry-run    # solo reportar
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Campos obligatorios — si cualquiera está vacío la fila se re-extrae
CHECK_FIELDS = [
    'Nombre_Titular',
    'Apellido_Titular',
    'Cedula_Titular',
    'Comentario',
]


def find_empty_rows(csv_path: str, check_fields: list[str]) -> list[dict]:
    """Retorna filas donde alguno de los campos críticos está vacío."""
    empty = []
    try:
        with open(csv_path, encoding='utf-8-sig', newline='') as fh:
            rows = list(csv.DictReader(fh))
        for row in rows:
            if not row.get('Numero_Contrato', '').strip():
                continue
            if not row.get('url', '').strip():
                continue
            if any(not row.get(f, '').strip() for f in check_fields if f in row):
                empty.append(row)
    except Exception as e:
        print(f'  [WARN] No se pudo leer {csv_path}: {e}')
    return empty


def update_csv(csv_path: str, updated_rows: dict[str, dict]) -> int:
    """Reemplaza filas en el CSV usando Numero_Contrato como clave. Retorna nº actualizadas."""
    try:
        with open(csv_path, encoding='utf-8-sig', newline='') as fh:
            reader = csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            rows = list(reader)
    except Exception as e:
        print(f'  [ERROR] No se pudo leer {csv_path}: {e}')
        return 0

    count = 0
    for i, row in enumerate(rows):
        num = row.get('Numero_Contrato', '').strip()
        if num in updated_rows:
            rows[i] = updated_rows[num]
            count += 1

    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return count


async def reprocess(
    output_dir: str,
    mode: str,
    dry_run: bool,
) -> None:
    from worldclass_scraper.config import PAGE_NAVIGATION_TIMEOUT, PAGE_ACTION_TIMEOUT, HEADLESS
    from worldclass_scraper.schemas import get_schema
    from worldclass_scraper.modules.browser import AsyncBrowserManager
    from worldclass_scraper.modules.auth import AsyncAuthManager
    from worldclass_scraper.modules.extractors import ContractExtractor

    schema   = get_schema(mode)
    base_url = schema.base_url
    email    = schema.email
    password = schema.password
    session  = os.path.join(output_dir, 'auth_session.json')

    # required + expected: campos que deben estar populated
    # excluye opcionales legítimamente vacíos (Email_Cotitular, etc.)
    check_fields = list(dict.fromkeys(schema.required_fields() + schema.expected_fields()))
    print(f'Campos a verificar: {check_fields}')

    # ── encontrar todos los CSVs con filas vacías ─────────────────────────
    csv_files = [
        p for p in Path(output_dir).rglob('*.csv')
        if not any(x in p.name for x in ('index', 'partial', 'recovery', 'reprocess'))
    ]

    jobs: dict[str, list[tuple[str, dict]]] = {}
    total_empty = 0

    for csv_path in sorted(csv_files):
        empty = find_empty_rows(str(csv_path), check_fields)
        if empty:
            jobs[str(csv_path)] = [(r['url'], r) for r in empty]
            total_empty += len(empty)
            print(f'  {len(empty):>3} vacías → {csv_path.name}')

    if not total_empty:
        print('No se encontraron filas con campos vacíos.')
        return

    print(f'\nTotal a re-extraer: {total_empty}')
    if dry_run:
        print('[DRY-RUN] Sin cambios.')
        return

    # ── autenticar ────────────────────────────────────────────────────────
    browser = AsyncBrowserManager(
        headless=HEADLESS,
        navigation_timeout=PAGE_NAVIGATION_TIMEOUT,
        action_timeout=PAGE_ACTION_TIMEOUT,
    )
    await browser.start()
    auth = AsyncAuthManager(browser, storage_path=session)
    try:
        await auth.load_session()
    except Exception:
        pass

    page = await browser.new_page()
    ok = await auth.ensure_authenticated(page, email, password, base_url,
                                         output_dir=output_dir)
    if not ok:
        print('[ERROR] No se pudo autenticar')
        await browser.close()
        return
    print('Autenticado ✓\n')

    extractor = ContractExtractor(schema, output_dir)
    ok_count = fail_count = skip_count = 0

    for csv_path, url_rows in jobs.items():
        updated: dict[str, dict] = {}
        for url, original_row in url_rows:
            num = original_row.get('Numero_Contrato', url.split('/')[-1])
            estado = original_row.get('Estado_Contrato', '')
            sede   = original_row.get('Sede', '')

            try:
                detail_page = await browser.new_page()
                try:
                    await detail_page.goto(url, wait_until='domcontentloaded',
                                           timeout=PAGE_NAVIGATION_TIMEOUT)
                    try:
                        await detail_page.wait_for_load_state('networkidle', timeout=15000)
                    except Exception:
                        pass

                    # re-auth si expiró durante la extracción
                    if 'login' in detail_page.url.lower():
                        await detail_page.close()
                        ok2 = await auth.ensure_authenticated(
                            page, email, password, base_url, output_dir=output_dir
                        )
                        if not ok2:
                            fail_count += 1
                            print(f'  ❌ {num} — sesión expirada, no se pudo re-auth')
                            continue
                        detail_page = await browser.new_page()
                        await detail_page.goto(url, wait_until='domcontentloaded',
                                               timeout=PAGE_NAVIGATION_TIMEOUT)
                        try:
                            await detail_page.wait_for_load_state('networkidle', timeout=15000)
                        except Exception:
                            pass

                    detail = await extractor.extract(detail_page, url, estado, sede)
                finally:
                    try:
                        await detail_page.close()
                    except Exception:
                        pass

                if detail and detail.get('Nombre_Titular', '').strip():
                    # combinar: mantener campos originales no vacíos, actualizar los vacíos
                    merged = {**original_row, **{k: v for k, v in detail.items() if v}}
                    merged['sitio'] = original_row.get('sitio', mode)
                    updated[num] = merged
                    ok_count += 1
                    print(f'  ✅ {num} → {detail.get("Nombre_Titular", "")} {detail.get("Apellido_Titular", "")}')
                else:
                    skip_count += 1
                    print(f'  ⚠️  {num} — sigue vacío después de re-extracción')

            except Exception as e:
                fail_count += 1
                print(f'  ❌ {num} — {e}')

        if updated:
            n = update_csv(csv_path, updated)
            print(f'  💾 {Path(csv_path).name}: {n} fila(s) actualizada(s)')

    await browser.close()

    print(f'\n{"─"*40}')
    print(f'  Actualizados : {ok_count}')
    print(f'  Sin datos    : {skip_count}')
    print(f'  Errores      : {fail_count}')


def main():
    p = argparse.ArgumentParser(description='Re-extrae filas con campos vacíos en CSVs')
    p.add_argument('--mode',    default='todos',
                   choices=['worldclass', 'discovery', 'todos'],
                   help='Sitio a procesar. "todos" procesa ambos (default: todos)')
    p.add_argument('--dry-run', action='store_true',
                   help='Solo reporta filas vacías sin modificar CSVs')
    args = p.parse_args()

    modes = ['worldclass', 'discovery'] if args.mode == 'todos' else [args.mode]

    for mode in modes:
        output_dir = f'output/{mode}'
        print(f'\n{"═"*40}')
        print(f'  Modo: {mode.upper()}  →  {output_dir}')
        print(f'{"═"*40}')
        asyncio.run(reprocess(
            output_dir=output_dir,
            mode=mode,
            dry_run=args.dry_run,
        ))


if __name__ == '__main__':
    main()
