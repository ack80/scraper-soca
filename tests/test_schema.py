"""Tests para modules/schema.py y los schemas de sitio.

Cubre:
  - BaseContractSchema: required_fields, is_valid, as_site_config
  - WorldclassSchema: campos, normalización, registry
  - DiscoverySchema: campos, normalización, registry
  - REGISTRY: get_schema, registered_names
"""
import pytest
from worldclass_scraper.modules.schema import BaseContractSchema, ExtractType, FieldSpec
from worldclass_scraper.schemas.worldclass import WorldclassSchema
from worldclass_scraper.schemas.discovery import DiscoverySchema
from worldclass_scraper.schemas import REGISTRY, get_schema, registered_names


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def wc():
    return WorldclassSchema()

@pytest.fixture
def dc():
    return DiscoverySchema()


# ── REGISTRY ──────────────────────────────────────────────────────────────────

def test_registry_contains_worldclass_and_discovery():
    names = registered_names()
    assert 'worldclass' in names
    assert 'discovery' in names

def test_get_schema_returns_correct_type():
    assert isinstance(get_schema('worldclass'), WorldclassSchema)
    assert isinstance(get_schema('discovery'), DiscoverySchema)

def test_get_schema_raises_for_unknown():
    with pytest.raises(KeyError):
        get_schema('tusasalud')

def test_all_registered_schemas_are_base_contract_schema():
    for name, schema in REGISTRY.items():
        assert isinstance(schema, BaseContractSchema), f'{name} no hereda de BaseContractSchema'


# ── FieldSpec ─────────────────────────────────────────────────────────────────

def test_fieldspec_defaults():
    f = FieldSpec('MiCampo')
    assert f.name == 'MiCampo'
    assert f.required is False
    assert f.extract_type == ExtractType.INPUT
    assert f.placeholder == ''
    assert f.index == 0

def test_fieldspec_required():
    f = FieldSpec('Cedula', required=True, placeholder='Cedula', index=0)
    assert f.required is True


# ── BaseContractSchema — vía WorldclassSchema ─────────────────────────────────

def test_required_fields_contains_expected(wc):
    required = wc.required_fields()
    assert 'Numero_Contrato'  in required
    assert 'Nombre_Titular'   in required
    assert 'Apellido_Titular' in required
    assert 'Cedula_Titular'   in required
    assert 'Sede'             in required
    assert 'Estado_Contrato'  in required
    assert 'Fecha_Creacion'   in required

def test_optional_fields_not_in_required(wc):
    required = set(wc.required_fields())
    for f in ['Comentario', 'Email_Titular', 'Nombre_Cotitular', 'Valor_Contrato']:
        assert f not in required

def test_fetchable_fields_excludes_injected(wc):
    """Sede y Estado_Contrato son inyectados por el scraper — no deben ser fetchable."""
    fetchable = wc.fetchable_fields()
    assert 'Sede' not in fetchable
    assert 'Estado_Contrato' not in fetchable

def test_fetchable_fields_includes_comentario(wc):
    """Comentario debe ser fetchable aunque sea opcional."""
    assert 'Comentario' in wc.fetchable_fields()

def test_fetchable_fields_includes_required_html_fields(wc):
    """Campos obligatorios extraídos del HTML deben ser fetchable."""
    fetchable = wc.fetchable_fields()
    assert 'Nombre_Titular' in fetchable
    assert 'Cedula_Titular' in fetchable
    assert 'Numero_Contrato' in fetchable

def test_is_valid_true_when_all_required_present(wc):
    data = {f: 'valor' for f in wc.required_fields()}
    assert wc.is_valid(data) is True

def test_is_valid_false_when_required_missing(wc):
    data = {f: 'valor' for f in wc.required_fields()}
    data['Nombre_Titular'] = ''
    assert wc.is_valid(data) is False

def test_is_valid_true_when_optional_missing(wc):
    data = {f: 'valor' for f in wc.required_fields()}
    data['Comentario'] = ''  # opcional vacío → sigue válido
    assert wc.is_valid(data) is True

def test_as_site_config_has_required_keys(wc):
    cfg = wc.as_site_config()
    for key in ('nombre', 'base_url', 'email', 'password', 'estados', 'sedes', 'filtros'):
        assert key in cfg, f'Clave "{key}" ausente en as_site_config()'

def test_as_site_config_nombre_matches_name(wc, dc):
    assert wc.as_site_config()['nombre'] == 'worldclass'
    assert dc.as_site_config()['nombre'] == 'discovery'


# ── WorldclassSchema ──────────────────────────────────────────────────────────

def test_worldclass_has_fields(wc):
    assert len(wc.fields) > 0

def test_worldclass_fields_have_unique_names(wc):
    names = [f.name for f in wc.fields]
    assert len(names) == len(set(names)), 'Nombres de campo duplicados'

def test_worldclass_normalize_estado_proce(wc):
    for variant in ('PROCESO', 'proceso', 'Proce.', 'PROCE'):
        assert wc.normalize_estado(variant) == 'PROCE'

def test_worldclass_normalize_estado_cash(wc):
    for variant in ('CASH', 'cash', 'EFECTIVO'):
        assert wc.normalize_estado(variant) == 'CASH'

def test_worldclass_normalize_estado_gasto_legal(wc):
    for variant in ('GASTO LEGAL', 'gastolegal', 'GASTO'):
        assert wc.normalize_estado(variant) == 'GASTO LEGAL'

def test_worldclass_normalize_estado_pedding(wc):
    for variant in ('PEDDING', 'PENDING', 'PENDIENTE'):
        assert wc.normalize_estado(variant) == 'PEDDING'

def test_worldclass_normalize_estado_unknown_returned_as_is(wc):
    assert wc.normalize_estado('NUEVO_ESTADO') == 'NUEVO_ESTADO'

def test_worldclass_normalize_sede_wcg(wc):
    assert wc.normalize_sede('WCG - GUAYAQUIL') == 'WCG - GUAYAQUIL'
    assert wc.normalize_sede('wcg - guayaquil') == 'WCG - GUAYAQUIL'

def test_worldclass_normalize_sede_wc_santo_domingo(wc):
    assert wc.normalize_sede('WC - Santo domingo') == 'WC - SANTO DOMINGO'

def test_worldclass_normalize_sede_empty(wc):
    assert wc.normalize_sede('') == ''

def test_worldclass_sedes_not_empty(wc):
    assert len(wc.sedes) > 0

def test_worldclass_estados_not_empty(wc):
    assert len(wc.estados) > 0

def test_worldclass_default_sede_in_sedes(wc):
    assert wc.default_sede in wc.sedes


# ── DiscoverySchema ───────────────────────────────────────────────────────────

def test_discovery_has_same_required_fields_as_worldclass(wc, dc):
    assert wc.required_fields() == dc.required_fields()

def test_discovery_has_same_field_names_as_worldclass(wc, dc):
    wc_names = [f.name for f in wc.fields]
    dc_names = [f.name for f in dc.fields]
    assert wc_names == dc_names, 'Los schemas deben tener los mismos campos en el mismo orden'

def test_discovery_normalize_sede_rapivisa(dc):
    assert dc.normalize_sede('PPR - RAPIVISA') == 'PPR - RAPIVISA'
    assert dc.normalize_sede('ppr - rapivisa') == 'PPR - RAPIVISA'

def test_discovery_normalize_sede_moreria(dc):
    assert dc.normalize_sede('DC - Moreria') == 'DC - MORERIA'

def test_discovery_normalize_estado_proce(dc):
    assert dc.normalize_estado('PROCESO') == 'PROCE'

def test_discovery_base_url_is_discovery(dc):
    assert 'discovery' in dc.base_url

def test_discovery_name(dc):
    assert dc.name == 'discovery'

def test_discovery_sedes_contains_rapivisa(dc):
    assert any('RAPIVISA' in s.upper() for s in dc.sedes)


# ── Extensibilidad — simular nuevo sitio ──────────────────────────────────────

def test_new_site_schema_can_be_created():
    """Verifica que crear un nuevo schema e integrarlo al registry es posible."""
    from worldclass_scraper.modules.schema import BaseContractSchema, FieldSpec, ExtractType

    class TuSaludSchema(BaseContractSchema):
        @property
        def name(self): return 'tusasalud'
        @property
        def base_url(self): return 'https://tusasalud.example.com'
        @property
        def email(self): return 'test@tusasalud.com'
        @property
        def password(self): return 'secret'
        @property
        def estados(self): return ['ACTIVO', 'CANCELADO']
        @property
        def sedes(self): return ['SEDE PRINCIPAL']
        @property
        def default_sede(self): return 'SEDE PRINCIPAL'
        @property
        def fecha_inicial(self): return '2024-01-01'
        @property
        def fecha_final(self): return '2026-12-31'
        @property
        def selectors(self): return {}
        @property
        def fields(self):
            return [
                FieldSpec('Numero_Contrato', required=True,  extract_type=ExtractType.COMPUTED),
                FieldSpec('Nombre_Titular',  required=True,  extract_type=ExtractType.INPUT, placeholder='Nombre'),
                FieldSpec('Comentario',      required=False, extract_type=ExtractType.COMMENT),
            ]
        def normalize_estado(self, e): return e.upper()
        def normalize_sede(self, s): return s.upper()

    schema = TuSaludSchema()
    assert schema.name == 'tusasalud'
    assert schema.required_fields() == ['Numero_Contrato', 'Nombre_Titular']
    assert 'Comentario' in schema.optional_fields()
    cfg = schema.as_site_config()
    assert cfg['nombre'] == 'tusasalud'
