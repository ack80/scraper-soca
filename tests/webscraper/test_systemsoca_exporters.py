import os
import tempfile

from webscraper.scrapers.systemsoca.exporters import ExcelExporter, ExportOrchestrator, slugify


class TestSlugify:
    def test_simple(self):
        assert slugify("WCG - GUAYAQUIL") == "wcg-guayaquil"

    def test_with_accents(self):
        assert slugify("WC - SANTO DOMINGO") == "wc-santo-domingo"

    def test_empty(self):
        assert slugify("") == "sin-sede"

    def test_special_chars(self):
        assert slugify("DC - MORERÍA") == "dc-moreria"


class TestExcelExporter:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.exporter = ExcelExporter(self.tmpdir)

    def test_export_csv(self):
        rows = [{"a": "1", "b": "2"}, {"a": "3", "b": "4"}]
        path = self.exporter.export_csv(rows, "test.csv")
        assert os.path.exists(path)
        with open(path) as f:
            content = f.read()
        assert "a,b" in content
        assert "1,2" in content

    def test_export_empty(self):
        path = self.exporter.export_csv([], "empty.csv")
        assert os.path.exists(path)

    def test_truncate_value(self):
        long_str = "x" * 40000
        result = ExcelExporter._truncate_value(long_str)
        assert len(result) <= 32767

    def test_truncate_short(self):
        assert ExcelExporter._truncate_value("hello") == "hello"


class TestExportOrchestrator:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.orch = ExportOrchestrator(self.tmpdir)

    def test_export_site_reports(self):
        rows = [
            {"Sede": "WCG - GUAYAQUIL", "Estado_Contrato": "CASH", "Numero": "WC-001"},
            {"Sede": "WCG - GUAYAQUIL", "Estado_Contrato": "CASH", "Numero": "WC-002"},
        ]
        self.orch.export_site_reports("worldclass", rows)
        sede_dir = os.path.join(self.tmpdir, "wcg-guayaquil")
        assert os.path.isdir(sede_dir)
        files = os.listdir(sede_dir)
        assert len(files) == 1
        assert files[0].endswith(".csv")

    def test_export_empty(self):
        self.orch.export_site_reports("worldclass", [])
