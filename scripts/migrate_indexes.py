"""Migración: genera índices JSON a partir de los CSV existentes.

Para ejecuciones hechas con la versión anterior del scraper que no
generaba _index.json, este script lee los CSV y crea los índices
con los contratos ya extraídos. ultima_pagina se deja en 0 porque
no se puede inferir de los CSV — el scraper con --resume recorrerá
página 1 y filtrará los contratos ya conocidos.

Uso:
    uv run python scripts/migrate_indexes.py
    uv run python scripts/migrate_indexes.py --output-dir output/worldclass --mode worldclass
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import unicodedata
from datetime import date
from pathlib import Path


def slugify(value: str) -> str:
    value = unicodedata.normalize('NFKD', str(value)).encode('ascii', 'ignore').decode('ascii')
    value = value.strip().lower()
    value = re.sub(r'[^a-z0-9]+', '-', value)
    value = re.sub(r'-{2,}', '-', value)
    return value.strip('-') or 'sin-sede'


def migrate(output_dir: str, mode: str) -> None:
    base = Path(output_dir)
    if not base.exists():
        print(f'[ERROR] Directorio no existe: {output_dir}')
        return

    created = 0
    skipped = 0

    for fpath in sorted(base.rglob('*.csv')):
        # ignorar archivos que no son reportes de contratos
        if any(x in fpath.name for x in ('index', 'partial', 'combinado', 'todos')):
            continue

        try:
            with open(fpath, encoding='utf-8-sig', newline='') as fh:
                rows = list(csv.DictReader(fh))
        except Exception as exc:
            print(f'  [WARN] No se pudo leer {fpath}: {exc}')
            continue

        if not rows or 'Numero_Contrato' not in (rows[0] if rows else {}):
            continue

        # obtener sede y estado desde los datos del CSV
        sede_name  = (rows[0].get('Sede') or '').strip()
        estado_name = (rows[0].get('Estado_Contrato') or '').strip()

        # fallback: inferir del nombre del archivo
        if not sede_name or not estado_name:
            m = re.search(r'contratos_\w+_(.+?)_([^_]+)_\d{8}\.csv', fpath.name)
            if m:
                sede_name   = m.group(1).replace('-', ' ')
                estado_name = m.group(2).replace('-', ' ')

        if not sede_name or not estado_name:
            print(f'  [SKIP] No se pudo inferir sede/estado: {fpath.name}')
            continue

        contratos = [
            r.get('Numero_Contrato', '').strip()
            for r in rows
            if r.get('Numero_Contrato', '').strip()
        ]

        sede_slug   = slugify(sede_name)
        estado_slug = slugify(estado_name)

        reports_dir = base / mode / sede_slug / 'reports'
        reports_dir.mkdir(parents=True, exist_ok=True)
        index_path  = reports_dir / f'{sede_slug}_{estado_slug}_index.json'

        if index_path.exists():
            existing = json.loads(index_path.read_text(encoding='utf-8'))
            # si ya tiene páginas conocidas (escrito por el scraper nuevo), no pisar
            if existing.get('ultima_pagina', 0) > 0:
                print(f'  SKIP (índice con páginas conocidas): {index_path.name}')
                skipped += 1
                continue
            # si es un índice de migración anterior, actualizar contratos
            merged = list({*existing.get('contratos', []), *contratos})
            existing['contratos'] = merged
            existing['extraidos'] = len(merged)
            index_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'  ACTUALIZADO: {index_path}  ({len(merged)} contratos)')
            created += 1
            continue

        data = {
            'sede':          sede_slug,
            'estado':        estado_slug,
            'mode':          mode,
            'ultima_pagina': 0,      # desconocida — scraper recorrerá p1 y filtrará
            'total_paginas': 0,      # desconocida — se actualiza al correr --resume
            'extraidos':     len(contratos),
            'contratos':     contratos,
            'fecha':         date.today().isoformat(),
            'migrated':      True,
        }
        index_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'  CREADO: {index_path}  ({len(contratos)} contratos, sede={sede_slug}, estado={estado_slug})')
        created += 1

    print(f'\nMigración completa: {created} índice(s) creado(s)/actualizado(s), {skipped} omitido(s).')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Migra CSVs existentes a índices JSON de progreso')
    parser.add_argument('--output-dir', default='output/worldclass', help='Directorio de salida del scraper')
    parser.add_argument('--mode', default='worldclass', help='Modo del scraper (worldclass, discovery, todos)')
    args = parser.parse_args()
    migrate(args.output_dir, args.mode)
