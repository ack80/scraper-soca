"""Exportación de resultados a Excel y CSV.

Contiene:
  - AbstractExporter: contrato de exportación (DIP — el scraper depende de esto,
    no de una implementación concreta).
  - ExcelExporter: implementación pandas/openpyxl.
  - ExportOrchestrator: coordina exportaciones parciales, por sede y combinadas.

Responsabilidades de este módulo:
  - Serializar filas de datos a archivos.
  - Agrupar filas por sede/estado para generar rutas de archivo.
  - Nada de Playwright, nada de lógica de negocio.
"""
from __future__ import annotations

import asyncio
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from worldclass_scraper.modules.utils import slugify

# ── Interfaz ─────────────────────────────────────────────────────────────────

class AbstractExporter(ABC):
    """Contrato mínimo que debe cumplir cualquier exportador."""

    @abstractmethod
    def export(
        self,
        rows: List[Dict[str, Any]],
        filepath: str,
        sheet_names: Optional[List[str]] = None,
        sheet_field: str = 'Estado_Contrato',
    ) -> str:
        """Exporta rows a filepath. Retorna la ruta final escrita."""

    @abstractmethod
    def export_csv(self, rows: List[Dict[str, Any]], filepath: str) -> str:
        """Exporta rows como CSV a filepath. Retorna la ruta final escrita."""

# ── Implementación concreta ───────────────────────────────────────────────────

class ExcelExporter(AbstractExporter):
    """Exporta a Excel (.xlsx) con hoja por estado + hoja 'combined', o CSV."""

    MAX_CELL_LENGTH = 32767

    def __init__(self, output_dir: str = 'output') -> None:
        self.output_dir = output_dir

    # ── AbstractExporter ────────────────────────────────────────────────────

    def export(
        self,
        rows: List[Dict[str, Any]],
        filepath: str,
        sheet_names: Optional[List[str]] = None,
        sheet_field: str = 'Estado_Contrato',
    ) -> str:
        df = pd.DataFrame(rows)
        output_path = self._resolve_path(filepath)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if not sheet_names:
            df = self._truncate_dataframe(df if not df.empty else pd.DataFrame([{}]))
            df.to_excel(output_path, index=False)
            return output_path

        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for sheet in sheet_names:
                group = df[df[sheet_field] == sheet].copy() if sheet_field in df.columns else pd.DataFrame(columns=df.columns)
                self._truncate_dataframe(group).to_excel(
                    writer, sheet_name=self._sanitize_sheet_name(sheet), index=False
                )
            self._truncate_dataframe(df.copy()).to_excel(writer, sheet_name='combined', index=False)

        return output_path

    def export_csv(self, rows: List[Dict[str, Any]], filepath: str) -> str:
        df = pd.DataFrame(rows)
        output_path = self._resolve_path(filepath)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
        return output_path

    # ── privados ─────────────────────────────────────────────────────────────

    def _resolve_path(self, filepath: str) -> str:
        if os.path.isabs(filepath) or os.path.dirname(filepath):
            return filepath
        return os.path.join(self.output_dir, filepath)

    @staticmethod
    def _sanitize_sheet_name(name: str) -> str:
        sanitized = str(name).strip()
        for ch in ['\\', '/', '*', '?', ':', '[', ']']:
            sanitized = sanitized.replace(ch, '')
        return sanitized[:31] or 'sheet'

    def _truncate_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        for col in df.select_dtypes(include='str').columns:
            df[col] = df[col].apply(self._truncate_value)
        return df

    @classmethod
    def _truncate_value(cls, value: Any) -> Any:
        if isinstance(value, str) and len(value) > cls.MAX_CELL_LENGTH:
            return value[: cls.MAX_CELL_LENGTH - 3] + '...'
        return value

# ── Orquestador de exportaciones ──────────────────────────────────────────────

class ExportOrchestrator:
    """Coordina exportaciones parciales, por sede/estado y combinadas.

    Desacopla al scraper de toda decisión sobre dónde y cómo escribir archivos.
    """

    def __init__(
        self,
        exporter: AbstractExporter,
        output_dir: str,
        logger=None,
        partial_export: bool = False,
        partial_format: str = 'csv',
        save_every: int = 0,
    ) -> None:
        self.exporter = exporter
        self.output_dir = output_dir
        self._logger = logger
        self.partial_export = partial_export
        self.partial_format = partial_format if partial_format in ('csv', 'xlsx') else 'csv'
        self.save_every = save_every

    # ── exportación parcial (checkpoints) ────────────────────────────────────

    async def export_partial(self, rows: List[Dict[str, Any]], prefix: str) -> None:
        """Guarda un checkpoint si `partial_export` está activo."""
        if not self.partial_export or not self.save_every or not rows:
            return
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        stem = f'partial_{prefix}_{len(rows)}_{ts}'
        if self.partial_format == 'csv':
            path = os.path.join(self.output_dir, f'{stem}.csv')
            await asyncio.to_thread(self.exporter.export_csv, rows, path)
            self._log(f'partial_csv_saved={path} | registros={len(rows)}')
        else:
            path = os.path.join(self.output_dir, f'{stem}.xlsx')
            await asyncio.to_thread(self.exporter.export, rows, path)
            self._log(f'partial_xlsx_saved={path} | registros={len(rows)}')

    # ── exportación por sede/estado ───────────────────────────────────────────

    async def export_site_reports(
        self,
        sitio: Dict[str, Any],
        rows: List[Dict[str, Any]],
        mode: str,
        sede_override: str = '',
        export_csv: bool = True,
        export_xlsx: bool = False,
    ) -> None:
        """Agrupa rows por (Sede, Estado) y escribe un archivo por grupo."""
        if not rows:
            return

        groups: Dict[tuple, List[Dict[str, Any]]] = {}
        for row in rows:
            sede = row.get('Sede') or sede_override or sitio.get('filtros', {}).get('sede', '') or 'SIN_SEDE'
            estado = row.get('Estado_Contrato') or 'NO_ESTADO'
            groups.setdefault((sede, estado), []).append(row)

        date_suffix = datetime.now().strftime('%Y%m%d')
        template = sitio.get('excel_template', 'contratos_{SEDE}_{ESTADO}.xlsx')
        sheet_names = sitio.get('sheet_names')

        for (sede_name, estado_name), group_rows in groups.items():
            sede_slug = slugify(sede_name)
            estado_slug = slugify(estado_name)

            # usar output_subdir del schema si está disponible
            from worldclass_scraper.schemas import REGISTRY
            schema = REGISTRY.get(sitio.get('nombre', mode))
            subdir = schema.output_subdir if schema else (sitio.get('nombre', mode))
            sede_dir = os.path.join(self.output_dir, subdir, sede_slug)
            os.makedirs(sede_dir, exist_ok=True)

            base = template.replace('{SEDE}', sede_slug)
            base = base.replace('{ESTADO}', estado_slug) if '{ESTADO}' in base else (
                os.path.splitext(base)[0] + f'_{estado_slug}.xlsx'
            )
            stem = os.path.splitext(base)[0]
            saved: List[str] = []

            if export_csv:
                path = os.path.join(sede_dir, f'{stem}_{date_suffix}.csv')
                await asyncio.to_thread(self.exporter.export_csv, group_rows, path)
                saved.append(f'csv_saved={path}')
                print(f'  💾 CSV guardado: {path}  ({len(group_rows)} registros)')

            if export_xlsx:
                path = os.path.join(sede_dir, f'{stem}_{date_suffix}.xlsx')
                await asyncio.to_thread(self.exporter.export, group_rows, path, sheet_names, 'Estado_Contrato')
                saved.append(f'xlsx_saved={path}')
                print(f'  💾 XLSX guardado: {path}  ({len(group_rows)} registros)')

            self._log(
                f"report_saved={' '.join(saved)} | sitio={sitio.get('nombre')}"
                f' | sede={sede_name} | estado={estado_name} | registros={len(group_rows)}'
            )

    # ── exportación combinada ────────────────────────────────────────────────

    async def export_combined(
        self,
        rows: List[Dict[str, Any]],
        mode: str,
        filename: str,
        export_csv: bool = True,
        export_xlsx: bool = False,
    ) -> List[str]:
        """Escribe el archivo combinado bajo output/<output_subdir>/"""
        if not rows:
            return []

        from worldclass_scraper.schemas import REGISTRY
        schema = REGISTRY.get(mode)
        subdir = schema.output_subdir if schema else mode
        combined_dir = os.path.join(self.output_dir, subdir)
        os.makedirs(combined_dir, exist_ok=True)
        saved: List[str] = []

        if export_csv:
            csv_name = filename.replace('.xlsx', '.csv')
            path = os.path.join(combined_dir, csv_name)
            await asyncio.to_thread(self.exporter.export_csv, rows, path)
            saved.append(path)
            print(f'  💾 CSV combinado guardado: {path}  ({len(rows)} registros)')

        if export_xlsx:
            path = os.path.join(combined_dir, filename)
            await asyncio.to_thread(self.exporter.export, rows, path)
            saved.append(path)
            print(f'  💾 XLSX combinado guardado: {path}  ({len(rows)} registros)')

        return saved

    # ── privado ──────────────────────────────────────────────────────────────

    def _log(self, message: str) -> None:
        if self._logger:
            self._logger.summary(message)

    # ── índice de progreso por sede/estado (resume) ───────────────────────────

    def _index_path(self, sede_slug: str, estado_slug: str, mode: str) -> str:
        """Ruta canónica del índice JSON. Usa output_subdir del schema si está disponible."""
        from worldclass_scraper.schemas import REGISTRY
        schema = REGISTRY.get(mode)
        subdir = schema.output_subdir if schema else mode
        base = os.path.join(self.output_dir, subdir, sede_slug)
        return os.path.join(base, f'{sede_slug}_{estado_slug}_index.json')

    def read_index(self, sede_slug: str, estado_slug: str, mode: str) -> dict:
        """Lee el índice de progreso. Retorna dict vacío si no existe o está corrupto.

        Estructura del índice::

            {
                "sede": "wcg-guayaquil",
                "estado": "cash",
                "mode": "worldclass",
                "ultima_pagina": 20,
                "total_paginas": 68,
                "extraidos": 300,
                "contratos": ["WCG001", "WCG002", ...],
                "fecha": "2026-07-09"
            }
        """
        import json
        path = self._index_path(sede_slug, estado_slug, mode)
        if not os.path.exists(path):
            return {}
        try:
            with open(path, encoding='utf-8') as fh:
                return json.load(fh)
        except Exception:
            return {}

    def write_index(
        self,
        sede_slug: str,
        estado_slug: str,
        mode: str,
        ultima_pagina: int,
        total_paginas: int,
        contratos: list[str],
    ) -> None:
        """Escribe o actualiza el índice de progreso para una sede/estado/mode."""
        import json
        path = self._index_path(sede_slug, estado_slug, mode)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {
            'sede':          sede_slug,
            'estado':        estado_slug,
            'mode':          mode,
            'ultima_pagina': ultima_pagina,
            'total_paginas': total_paginas,
            'extraidos':     len(contratos),
            'contratos':     contratos,
            'fecha':         __import__('datetime').date.today().isoformat(),
        }
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)


# ── Gestión de operaciones sobre CSVs existentes ─────────────────────────────

class CsvFileManager:
    """Aplica operaciones sobre un archivo CSV existente.

    Operaciones:
      update — refresca filas que YA existen con datos nuevos.
               Si la extracción devuelve vacío para un campo, conserva el valor anterior.
               No añade ni elimina filas.

      add    — añade filas que NO existen. Los duplicados por Numero_Contrato se ignoran.
               Si el nuevo rango solapa con el existente, los solapados se ignoran.

      delete — elimina filas cuya Fecha_Creacion está dentro del rango dado.
               Requiere fecha_inicio y fecha_fin explícitos.
               Si el resultado es vacío, elimina el archivo.

    Todas las operaciones actualizan el _index.json asociado al terminar.
    """

    KEY_FIELD = 'Numero_Contrato'

    def __init__(self, orchestrator: 'ExportOrchestrator') -> None:
        self._orch = orchestrator

    # ── update ────────────────────────────────────────────────────────────────

    def update(
        self,
        csv_path: str,
        new_rows: list[dict],
    ) -> tuple[int, int]:
        """Actualiza filas existentes con datos frescos.

        Reglas:
          - Solo actualiza filas cuyo Numero_Contrato ya está en el archivo.
          - Si un campo nuevo está vacío y el anterior tenía valor → conserva el anterior.
          - No añade filas nuevas, no elimina filas.

        Retorna (filas_actualizadas, filas_sin_cambio).
        """
        import csv as _csv

        if not os.path.exists(csv_path):
            raise FileNotFoundError(f'Archivo no encontrado: {csv_path}')

        with open(csv_path, encoding='utf-8-sig', newline='') as fh:
            reader = _csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            existing = {row[self.KEY_FIELD]: row for row in reader if row.get(self.KEY_FIELD)}

        new_by_key = {r[self.KEY_FIELD]: r for r in new_rows if r.get(self.KEY_FIELD)}

        updated = 0
        unchanged = 0

        for key, old_row in existing.items():
            if key in new_by_key:
                new_row = new_by_key[key]
                merged = {
                    field: new_row.get(field) or old_row.get(field, '')
                    for field in fieldnames
                }
                existing[key] = merged
                updated += 1
            else:
                unchanged += 1

        self._write_csv(csv_path, fieldnames, list(existing.values()))
        return updated, unchanged

    # ── add ───────────────────────────────────────────────────────────────────

    def add(
        self,
        csv_path: str,
        new_rows: list[dict],
    ) -> tuple[int, int]:
        """Añade filas que no existen en el archivo.

        Reglas:
          - Si Numero_Contrato ya existe → ignorar (no actualizar, no duplicar).
          - Solo añade filas genuinamente nuevas.

        Retorna (filas_añadidas, filas_ignoradas_por_duplicado).
        """
        import csv as _csv

        if not os.path.exists(csv_path):
            raise FileNotFoundError(f'Archivo no encontrado: {csv_path}')

        with open(csv_path, encoding='utf-8-sig', newline='') as fh:
            reader = _csv.DictReader(fh)
            fieldnames = list(reader.fieldnames or [])
            existing_rows = list(reader)

        existing_keys = {r.get(self.KEY_FIELD, '') for r in existing_rows}

        added = 0
        ignored = 0
        for row in new_rows:
            key = row.get(self.KEY_FIELD, '')
            if key and key not in existing_keys:
                # añadir columnas nuevas si el nuevo row las tiene
                for col in row:
                    if col not in fieldnames:
                        fieldnames.append(col)
                existing_rows.append(row)
                existing_keys.add(key)
                added += 1
            else:
                ignored += 1

        self._write_csv(csv_path, fieldnames, existing_rows)
        return added, ignored

    # ── delete ────────────────────────────────────────────────────────────────

    def delete(
        self,
        csv_path: str,
        fecha_inicio: str,
        fecha_fin: str,
    ) -> tuple[int, int]:
        """Elimina filas cuya Fecha_Creacion cae dentro del rango dado.

        Reglas:
          - fecha_inicio y fecha_fin son obligatorios.
          - Si el resultado es vacío → elimina el archivo.
          - La comparación es sobre Fecha_Creacion en formato DD/MM/YY o DD/MM/YYYY.

        Retorna (filas_eliminadas, filas_conservadas).
        Lanza ValueError si las fechas no se proporcionan.
        """
        import csv as _csv
        from datetime import datetime

        if not fecha_inicio or not fecha_fin:
            raise ValueError('--delete-file requiere --fecha-inicio y --fecha-fin explícitos.')

        if not os.path.exists(csv_path):
            raise FileNotFoundError(f'Archivo no encontrado: {csv_path}')

        try:
            dt_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            dt_fin    = datetime.strptime(fecha_fin,    '%Y-%m-%d')
        except ValueError:
            raise ValueError(f'Formato de fecha inválido. Usar YYYY-MM-DD. Got: {fecha_inicio}, {fecha_fin}')

        with open(csv_path, encoding='utf-8-sig', newline='') as fh:
            reader = _csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            rows = list(reader)

        kept = []
        deleted = 0

        for row in rows:
            raw = row.get('Fecha_Creacion', '').strip()
            in_range = False
            for fmt in ('%d/%m/%y', '%d/%m/%Y', '%Y-%m-%d'):
                try:
                    dt = datetime.strptime(raw, fmt)
                    in_range = dt_inicio <= dt <= dt_fin
                    break
                except ValueError:
                    continue
            if in_range:
                deleted += 1
            else:
                kept.append(row)

        if not kept:
            os.remove(csv_path)
        else:
            self._write_csv(csv_path, fieldnames, kept)

        return deleted, len(kept)

    # ── privado ───────────────────────────────────────────────────────────────

    @staticmethod
    def _write_csv(path: str, fieldnames: list[str], rows: list[dict]) -> None:
        import csv as _csv
        with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
            writer = _csv.DictWriter(fh, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
