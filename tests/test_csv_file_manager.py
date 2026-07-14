"""Tests para CsvFileManager — update, add, delete."""
import csv
import os
import pytest
from worldclass_scraper.modules.exporters import CsvFileManager, ExcelExporter, ExportOrchestrator

FIELDNAMES = ['Numero_Contrato', 'Fecha_Creacion', 'Sede', 'Estado_Contrato',
              'Nombre_Titular', 'Apellido_Titular', 'Cedula_Titular', 'Comentario']

BASE_ROWS = [
    {'Numero_Contrato': 'WCG001', 'Fecha_Creacion': '01/01/23', 'Sede': 'WCG - GUAYAQUIL',
     'Estado_Contrato': 'CASH', 'Nombre_Titular': 'Ana', 'Apellido_Titular': 'Gomez',
     'Cedula_Titular': '1234567890', 'Comentario': 'comentario original'},
    {'Numero_Contrato': 'WCG002', 'Fecha_Creacion': '15/06/24', 'Sede': 'WCG - GUAYAQUIL',
     'Estado_Contrato': 'CASH', 'Nombre_Titular': 'Luis', 'Apellido_Titular': 'Perez',
     'Cedula_Titular': '0987654321', 'Comentario': 'comentario luis'},
    {'Numero_Contrato': 'WCG003', 'Fecha_Creacion': '10/03/25', 'Sede': 'WCG - GUAYAQUIL',
     'Estado_Contrato': 'CASH', 'Nombre_Titular': 'Maria', 'Apellido_Titular': 'Lopez',
     'Cedula_Titular': '1111111111', 'Comentario': ''},
]


def write_csv(path: str, rows: list[dict]) -> None:
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: str) -> list[dict]:
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def make_mgr(tmp_path) -> CsvFileManager:
    orch = ExportOrchestrator(ExcelExporter(str(tmp_path)), str(tmp_path))
    return CsvFileManager(orch)


# ── update ────────────────────────────────────────────────────────────────────

class TestUpdate:
    def test_updates_existing_rows(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        new = [{'Numero_Contrato': 'WCG001', 'Comentario': 'comentario nuevo',
                'Nombre_Titular': 'Ana Actualizada', 'Apellido_Titular': 'Gomez',
                'Cedula_Titular': '1234567890', 'Fecha_Creacion': '01/01/23',
                'Sede': 'WCG - GUAYAQUIL', 'Estado_Contrato': 'CASH'}]

        updated, unchanged = mgr.update(path, new)
        assert updated == 1
        assert unchanged == 2

        rows = read_csv(path)
        wcg001 = next(r for r in rows if r['Numero_Contrato'] == 'WCG001')
        assert wcg001['Nombre_Titular'] == 'Ana Actualizada'
        assert wcg001['Comentario'] == 'comentario nuevo'

    def test_preserves_previous_value_when_new_is_empty(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        # nuevo row tiene Comentario vacío — debe conservar el anterior
        new = [{'Numero_Contrato': 'WCG001', 'Comentario': '',
                'Nombre_Titular': 'Ana', 'Apellido_Titular': 'Gomez',
                'Cedula_Titular': '1234567890', 'Fecha_Creacion': '01/01/23',
                'Sede': 'WCG - GUAYAQUIL', 'Estado_Contrato': 'CASH'}]

        mgr.update(path, new)
        rows = read_csv(path)
        wcg001 = next(r for r in rows if r['Numero_Contrato'] == 'WCG001')
        assert wcg001['Comentario'] == 'comentario original'  # conservado

    def test_does_not_add_new_rows(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        new = [{'Numero_Contrato': 'WCG999', 'Nombre_Titular': 'Nuevo',
                'Apellido_Titular': 'Contrato', 'Cedula_Titular': '9999999999',
                'Fecha_Creacion': '01/01/25', 'Sede': 'WCG - GUAYAQUIL',
                'Estado_Contrato': 'CASH', 'Comentario': ''}]

        mgr.update(path, new)
        rows = read_csv(path)
        assert len(rows) == 3  # sin cambio en el total
        assert not any(r['Numero_Contrato'] == 'WCG999' for r in rows)

    def test_raises_if_file_not_found(self, tmp_path):
        mgr = make_mgr(tmp_path)
        with pytest.raises(FileNotFoundError):
            mgr.update(str(tmp_path / 'noexiste.csv'), [])


# ── add ───────────────────────────────────────────────────────────────────────

class TestAdd:
    def test_adds_new_rows(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        new = [{'Numero_Contrato': 'WCG010', 'Nombre_Titular': 'Carlos',
                'Apellido_Titular': 'Ruiz', 'Cedula_Titular': '2222222222',
                'Fecha_Creacion': '01/01/22', 'Sede': 'WCG - GUAYAQUIL',
                'Estado_Contrato': 'CASH', 'Comentario': 'nuevo'}]

        added, ignored = mgr.add(path, new)
        assert added == 1
        assert ignored == 0
        rows = read_csv(path)
        assert len(rows) == 4

    def test_ignores_duplicates(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        # WCG001 ya existe
        new = [{'Numero_Contrato': 'WCG001', 'Nombre_Titular': 'Duplicado',
                'Apellido_Titular': 'X', 'Cedula_Titular': '1234567890',
                'Fecha_Creacion': '01/01/23', 'Sede': 'WCG - GUAYAQUIL',
                'Estado_Contrato': 'CASH', 'Comentario': ''}]

        added, ignored = mgr.add(path, new)
        assert added == 0
        assert ignored == 1
        rows = read_csv(path)
        assert len(rows) == 3  # sin cambio

    def test_overlap_adds_only_new(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        # WCG001 existe, WCG999 no existe
        new = [
            {'Numero_Contrato': 'WCG001', 'Nombre_Titular': 'Ana', 'Apellido_Titular': 'G',
             'Cedula_Titular': '1234567890', 'Fecha_Creacion': '01/01/23',
             'Sede': 'WCG - GUAYAQUIL', 'Estado_Contrato': 'CASH', 'Comentario': ''},
            {'Numero_Contrato': 'WCG999', 'Nombre_Titular': 'Nuevo', 'Apellido_Titular': 'X',
             'Cedula_Titular': '9999999999', 'Fecha_Creacion': '01/01/20',
             'Sede': 'WCG - GUAYAQUIL', 'Estado_Contrato': 'CASH', 'Comentario': ''},
        ]
        added, ignored = mgr.add(path, new)
        assert added == 1
        assert ignored == 1


# ── delete ────────────────────────────────────────────────────────────────────

class TestDelete:
    def test_deletes_rows_in_range(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        # WCG001 es 01/01/23, WCG002 es 15/06/24 — ambos en rango
        deleted, kept = mgr.delete(path, '2023-01-01', '2024-12-31')
        assert deleted == 2
        assert kept == 1
        rows = read_csv(path)
        assert len(rows) == 1
        assert rows[0]['Numero_Contrato'] == 'WCG003'

    def test_raises_without_dates(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)
        with pytest.raises(ValueError, match='requiere'):
            mgr.delete(path, '', '')

    def test_raises_with_partial_dates(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)
        with pytest.raises(ValueError):
            mgr.delete(path, '2023-01-01', '')

    def test_removes_file_when_all_deleted(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        deleted, kept = mgr.delete(path, '2020-01-01', '2030-12-31')
        assert deleted == 3
        assert kept == 0
        assert not os.path.exists(path)  # archivo eliminado

    def test_preserves_rows_outside_range(self, tmp_path):
        path = str(tmp_path / 'test.csv')
        write_csv(path, BASE_ROWS)
        mgr = make_mgr(tmp_path)

        # solo elimina WCG003 (10/03/25)
        deleted, kept = mgr.delete(path, '2025-01-01', '2025-12-31')
        assert deleted == 1
        assert kept == 2
        rows = read_csv(path)
        nums = {r['Numero_Contrato'] for r in rows}
        assert 'WCG001' in nums
        assert 'WCG002' in nums
        assert 'WCG003' not in nums

    def test_raises_if_file_not_found(self, tmp_path):
        mgr = make_mgr(tmp_path)
        with pytest.raises(FileNotFoundError):
            mgr.delete(str(tmp_path / 'noexiste.csv'), '2023-01-01', '2024-12-31')
