"""Migra archivos de la estructura antigua a la nueva.

Estructura antigua:
  output/<mode>/<mode>/<sede-slug>/reports/<archivo>

Estructura nueva:
  output/<output_subdir>/<sede-slug>/<archivo>

Ejemplo:
  output/worldclass/worldclass/wcg-guayaquil/reports/contratos_*.csv
  → output/agencias/worldclass/wcg-guayaquil/contratos_*.csv

Uso:
    uv run python scripts/migrate_output.py
    uv run python scripts/migrate_output.py --dry-run
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def migrate(base_output: Path, dry_run: bool) -> None:
    from worldclass_scraper.schemas import REGISTRY

    moved = 0
    skipped = 0

    for schema in REGISTRY.values():
        mode = schema.name
        subdir = schema.output_subdir

        # ruta antigua: output/<mode>/<mode>/<sede-slug>/reports/
        old_root = base_output / mode / mode
        if not old_root.exists():
            print(f'  [SKIP] No existe ruta antigua: {old_root}')
            continue

        # nueva raíz: output/<output_subdir>/
        new_root = base_output / subdir

        for sede_dir in sorted(old_root.iterdir()):
            if not sede_dir.is_dir():
                continue

            reports_dir = sede_dir / 'reports'
            if not reports_dir.exists():
                # puede que ya estén en sede_dir directamente
                reports_dir = sede_dir

            new_sede_dir = new_root / sede_dir.name

            for fpath in sorted(reports_dir.iterdir()):
                if not fpath.is_file():
                    continue

                dest = new_sede_dir / fpath.name

                if dest.exists():
                    print(f'  SKIP (ya existe): {dest}')
                    skipped += 1
                    continue

                print(f'  {"[DRY] " if dry_run else ""}MOVER: {fpath}')
                print(f'       → {dest}')

                if not dry_run:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(fpath), str(dest))
                moved += 1

        # limpiar directorios vacíos de la estructura antigua
        if not dry_run:
            _remove_empty_dirs(old_root)

    print(f'\n{"[DRY-RUN] " if dry_run else ""}Migración: {moved} archivo(s) movido(s), {skipped} omitido(s).')


def _remove_empty_dirs(path: Path) -> None:
    for sub in sorted(path.rglob('*'), reverse=True):
        if sub.is_dir():
            try:
                sub.rmdir()  # solo elimina si está vacío
            except OSError:
                pass
    try:
        path.rmdir()
    except OSError:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description='Migra output a nueva estructura de carpetas')
    parser.add_argument('--output-dir', default='output', help='Directorio raíz de output (default: output)')
    parser.add_argument('--dry-run', action='store_true', help='Solo reportar sin mover archivos')
    args = parser.parse_args()

    base = Path(args.output_dir)
    if not base.exists():
        print(f'[ERROR] Directorio no existe: {base}')
        return

    print(f'{"[DRY-RUN] " if args.dry_run else ""}Migrando {base} ...\n')
    migrate(base, args.dry_run)


if __name__ == '__main__':
    main()
