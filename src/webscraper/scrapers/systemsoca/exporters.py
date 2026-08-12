import csv as _csv
import json
import os
import re
import unicodedata
from datetime import datetime
from typing import Any

import pandas as pd


def slugify(value: str) -> str:
    if not value:
        return "sin-sede"
    value = unicodedata.normalize("NFKD", str(value))
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    return value.strip("-") or "sin-sede"


class ExcelExporter:
    MAX_CELL_LENGTH = 32767

    def __init__(self, output_dir: str = "output") -> None:
        self.output_dir = output_dir

    def export(self, rows: list[dict], filepath: str) -> str:
        df = pd.DataFrame(rows)
        output_path = self._resolve_path(filepath)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df = self._truncate_dataframe(df if not df.empty else pd.DataFrame([{}]))
        df.to_excel(output_path, index=False)
        return output_path

    def export_csv(self, rows: list[dict], filepath: str) -> str:
        df = pd.DataFrame(rows)
        output_path = self._resolve_path(filepath)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        return output_path

    def _resolve_path(self, filepath: str) -> str:
        if os.path.isabs(filepath) or os.path.dirname(filepath):
            return filepath
        return os.path.join(self.output_dir, filepath)

    def _truncate_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        for col in df.select_dtypes(include="str").columns:
            df[col] = df[col].apply(self._truncate_value)
        return df

    @classmethod
    def _truncate_value(cls, value: Any) -> Any:
        if isinstance(value, str) and len(value) > cls.MAX_CELL_LENGTH:
            return value[: cls.MAX_CELL_LENGTH - 3] + "..."
        return value


class ExportOrchestrator:
    def __init__(self, output_dir: str, save_every: int = 50) -> None:
        self.output_dir = output_dir
        self.save_every = save_every
        self.exporter = ExcelExporter(output_dir)

    def export_site_reports(self, tenant_name: str, rows: list[dict]) -> None:
        if not rows:
            return
        groups: dict[tuple, list[dict]] = {}
        for row in rows:
            sede = row.get("Sede") or "SIN_SEDE"
            estado = row.get("Estado_Contrato") or "NO_ESTADO"
            groups.setdefault((sede, estado), []).append(row)

        date_suffix = datetime.now().strftime("%Y%m%d")
        for (sede_name, estado_name), group_rows in groups.items():
            sede_slug = slugify(sede_name)
            estado_slug = slugify(estado_name)
            sede_dir = os.path.join(self.output_dir, sede_slug)
            os.makedirs(sede_dir, exist_ok=True)
            stem = f"{tenant_name}_{sede_slug}_{estado_slug}_{date_suffix}"
            csv_path = os.path.join(sede_dir, f"{stem}.csv")
            self.exporter.export_csv(group_rows, csv_path)

    def _index_path(self, output_dir: str, sede_slug: str, estado_slug: str) -> str:
        base = os.path.join(output_dir, sede_slug)
        return os.path.join(base, f"{sede_slug}_{estado_slug}_index.json")

    def read_index(self, output_dir: str, sede_slug: str, estado_slug: str) -> dict:
        path = self._index_path(output_dir, sede_slug, estado_slug)
        if not os.path.exists(path):
            return {}
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def write_index(self, output_dir: str, sede_slug: str, estado_slug: str,
                    ultima_pagina: int, total_paginas: int, contratos: list[str]) -> None:
        path = self._index_path(output_dir, sede_slug, estado_slug)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {
            "sede": sede_slug,
            "estado": estado_slug,
            "ultima_pagina": ultima_pagina,
            "total_paginas": total_paginas,
            "extraidos": len(contratos),
            "contratos": contratos,
            "fecha": datetime.now().strftime("%Y-%m-%d"),
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)


class CsvFileManager:
    KEY_FIELD = "Numero_Contrato"

    def __init__(self, orchestrator: ExportOrchestrator) -> None:
        self._orch = orchestrator

    def update(self, csv_path: str, new_rows: list[dict]) -> tuple[int, int]:
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Archivo no encontrado: {csv_path}")
        with open(csv_path, encoding="utf-8-sig", newline="") as fh:
            reader = _csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            existing = {row[self.KEY_FIELD]: row for row in reader if row.get(self.KEY_FIELD)}
        new_by_key = {r[self.KEY_FIELD]: r for r in new_rows if r.get(self.KEY_FIELD)}
        updated = 0
        unchanged = 0
        for key, old_row in existing.items():
            if key in new_by_key:
                new_row = new_by_key[key]
                merged = {field: new_row.get(field) or old_row.get(field, "") for field in fieldnames}
                existing[key] = merged
                updated += 1
            else:
                unchanged += 1
        self._write_csv(csv_path, fieldnames, list(existing.values()))
        return updated, unchanged

    def add(self, csv_path: str, new_rows: list[dict]) -> tuple[int, int]:
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Archivo no encontrado: {csv_path}")
        with open(csv_path, encoding="utf-8-sig", newline="") as fh:
            reader = _csv.DictReader(fh)
            fieldnames = list(reader.fieldnames or [])
            existing_rows = list(reader)
        existing_keys = {r.get(self.KEY_FIELD, "") for r in existing_rows}
        added = 0
        ignored = 0
        for row in new_rows:
            key = row.get(self.KEY_FIELD, "")
            if key and key not in existing_keys:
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

    def delete(self, csv_path: str, fecha_inicio: str, fecha_fin: str) -> tuple[int, int]:
        if not fecha_inicio or not fecha_fin:
            raise ValueError("--delete-file requiere --fecha-inicio y --fecha-fin explícitos.")
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Archivo no encontrado: {csv_path}")
        try:
            dt_inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d")
            dt_fin = datetime.strptime(fecha_fin, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Formato de fecha inválido. Usar YYYY-MM-DD.")
        with open(csv_path, encoding="utf-8-sig", newline="") as fh:
            reader = _csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            rows = list(reader)
        kept = []
        deleted = 0
        for row in rows:
            raw = row.get("Fecha_Creacion", "").strip()
            in_range = False
            for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d"):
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

    @staticmethod
    def _write_csv(path: str, fieldnames: list[str], rows: list[dict]) -> None:
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = _csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
