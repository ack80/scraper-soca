from webscraper.scrapers.sri.schema import SriSchema, TIPOS_COMPROBANTE, SriTipoComprobante


class TestSriSchema:
    def test_default_urls(self):
        s = SriSchema()
        assert "srienlinea.sri.gob.ec" in s.login_url
        assert "comprobantes" in s.jsf_url

    def test_selectors_present(self):
        s = SriSchema()
        assert s.selector_ruc == "#usuario"
        assert s.selector_password == "#password"
        assert s.selector_consultar


class TestTiposComprobante:
    def test_all_have_values(self):
        for t in TIPOS_COMPROBANTE:
            assert t.valor
            assert t.label
            assert t.carpeta

    def test_factura_present(self):
        factura = next(t for t in TIPOS_COMPROBANTE if t.valor == "1")
        assert factura.label == "Factura"

    def test_sri_tipo_dataclass(self):
        t = SriTipoComprobante(valor="1", label="Factura", carpeta="Factura")
        assert t.valor == "1"
