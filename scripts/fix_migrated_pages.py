"""Actualiza índices migrados calculando ultima_pagina desde extraidos/PAGE_SIZE.

Uso:
    uv run python scripts/fix_migrated_pages.py
    uv run python scripts/fix_migrated_pages.py --output-dir output/worldclass --page-size 15
"""
import argparse
import json
import math
from pathlib import Path


def fix(output_dir: str, page_size: int) -> None:
    indexes = sorted(Path(output_dir).rglob('*_index.json'))
    if not indexes:
        print(f'No se encontraron índices en {output_dir}')
        return

    updated = 0
    for p in indexes:
        try:
            data = json.loads(p.read_text(encoding='utf-8'))
        except Exception as exc:
            print(f'  [SKIP] No se pudo leer {p.name}: {exc}')
            continue

        if not data.get('migrated'):
            continue
        if data.get('ultima_pagina', 0) > 0:
            print(f'  SKIP (ya tiene ultima_pagina={data["ultima_pagina"]}): {p.name}')
            continue

        extraidos = data.get('extraidos', 0)
        if extraidos <= 0:
            print(f'  SKIP (0 extraidos): {p.name}')
            continue

        ultima = math.ceil(extraidos / page_size)
        data['ultima_pagina'] = ultima
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'  UPDATED: {p.name}  extraidos={extraidos}  ultima_pagina={ultima}')
        updated += 1

    print(f'\n{updated} índice(s) actualizados.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', default='output/worldclass')
    parser.add_argument('--page-size',  type=int, default=15,
                        help='Contratos por página del sitio (default: 15)')
    args = parser.parse_args()
    fix(args.output_dir, args.page_size)
