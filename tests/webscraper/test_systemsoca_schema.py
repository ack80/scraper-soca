from webscraper.scrapers.systemsoca.schema import BaseTenant, ExtractType, FieldSpec
from webscraper.scrapers.systemsoca.tenants.worldclass import WorldclassTenant
from webscraper.scrapers.systemsoca.tenants.discovery import DiscoveryTenant
from webscraper.scrapers.systemsoca.extractors import ContractExtractor


class TestFieldSpec:
    def test_defaults(self):
        f = FieldSpec(name="test")
        assert f.name == "test"
        assert f.required is False
        assert f.fetch is True
        assert f.expected is False
        assert f.extract_type == ExtractType.INPUT
        assert f.placeholder == ""
        assert f.index == 0
        assert f.pattern == ""
        assert f.js == ""
        assert f.saldo_label == ""
        assert f.saldo_part == ""


class TestWorldclassTenant:
    def setup_method(self):
        self.t = WorldclassTenant()

    def test_name(self):
        assert self.t.name == "worldclass"

    def test_base_url_default(self):
        assert "worldclass.systemsoca.com" in self.t.base_url

    def test_estados_default(self):
        estados = self.t.estados
        assert "CASH" in estados
        assert "PROCE" in estados

    def test_sedes_not_empty(self):
        assert len(self.t.sedes) > 0

    def test_fields_not_empty(self):
        assert len(self.t.fields) > 0

    def test_required_fields(self):
        required = self.t.required_fields()
        assert "Numero_Contrato" in required
        assert "Fecha_Creacion" in required
        assert "Sede" in required
        assert "Estado_Contrato" in required
        assert "Nombre_Titular" in required

    def test_fetchable_fields(self):
        fetchable = self.t.fetchable_fields()
        assert "Sede" not in fetchable
        assert "Estado_Contrato" not in fetchable
        assert "Numero_Contrato" in fetchable

    def test_normalize_estado(self):
        assert self.t.normalize_estado("PROCESO") == "PROCE"
        assert self.t.normalize_estado("CASH") == "CASH"
        assert self.t.normalize_estado("EFECTIVO") == "CASH"
        assert self.t.normalize_estado("GASTO LEGAL") == "GASTO LEGAL"
        assert self.t.normalize_estado("PENDIENTE") == "PEDDING"

    def test_normalize_sede(self):
        assert "GUAYAQUIL" in self.t.normalize_sede("WCG - GUAYAQUIL")
        assert "GUAYAQUIL" in self.t.normalize_sede("WC- - GUAYAQUIL")
        assert "SANTO DOMINGO" in self.t.normalize_sede("WC - SANTO DOMINGO")

    def test_is_valid_valid(self):
        data = {
            "Numero_Contrato": "WC-001",
            "Fecha_Creacion": "01/01/24",
            "Sede": "WCG - GUAYAQUIL",
            "Estado_Contrato": "CASH",
            "Nombre_Titular": "Juan",
            "Apellido_Titular": "Perez",
            "Cedula_Titular": "1234567890",
        }
        assert self.t.is_valid(data)

    def test_is_valid_invalid(self):
        assert not self.t.is_valid({"Numero_Contrato": "WC-001"})


class TestDiscoveryTenant:
    def setup_method(self):
        self.t = DiscoveryTenant()

    def test_name(self):
        assert self.t.name == "discovery"

    def test_base_url_default(self):
        assert "discovery.systemsoca.com" in self.t.base_url

    def test_fields_not_empty(self):
        assert len(self.t.fields) > 0

    def test_normalize_sede(self):
        assert "MORERIA" in self.t.normalize_sede("DC - MORERIA")
        assert "PRUEBA" in self.t.normalize_sede("PR - PRUEBA")


class TestContractExtractor:
    def setup_method(self):
        self.tenant = WorldclassTenant()
        self.extractor = ContractExtractor(self.tenant)

    def test_extract_fecha_creacion(self):
        body = "Fecha de Creacion: 15 DE ENERO DE 2024"
        result = self.extractor._extract_fecha_creacion(body)
        assert result == "15/01/24"

    def test_extract_fecha_creacion_no_match(self):
        assert self.extractor._extract_fecha_creacion("no date here") == ""

    def test_extract_fecha_creacion_different_format(self):
        body = "Fecha de Creacion: 01/02/2024"
        result = self.extractor._extract_fecha_creacion(body)
        assert result == "01/02/2024"
