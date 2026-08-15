"""Schema del scraper SRI — Comprobantes Electrónicos."""
from __future__ import annotations

from dataclasses import dataclass, field

from webscraper.shared.schema import BaseScraperSchema, ExtractType, FieldSpec


@dataclass
class SriTipoComprobante:
    valor: str
    label: str
    carpeta: str


TIPOS_COMPROBANTE: list[SriTipoComprobante] = [
    SriTipoComprobante("1", "Factura",                  "Factura"),
    SriTipoComprobante("6", "Comprobante de Retención", "Retencion"),
    SriTipoComprobante("5", "Nota de Crédito",          "NotaCredito"),
    SriTipoComprobante("4", "Nota de Débito",           "NotaDebito"),
    SriTipoComprobante("2", "Guía de Remisión",         "GuiaRemision"),
]


class SriSchema(BaseScraperSchema):
    """Schema del portal SRI — Comprobantes Electrónicos Recibidos."""

    # ── identidad ────────────────────────────────────────────────────────────

    @property
    def name(self) -> str:
        return "sri"

    @property
    def base_url(self) -> str:
        return "https://srienlinea.sri.gob.ec"

    # ── URLs específicas ──────────────────────────────────────────────────────

    @property
    def login_url(self) -> str:
        return "https://srienlinea.sri.gob.ec/sri-en-linea/contribuyente/perfil"

    @property
    def navegacion_url(self) -> str:
        return (
            "https://srienlinea.sri.gob.ec/tuportal-internet/"
            "accederAplicacion.jspa?redireccion=57&idGrupo=55"
        )

    @property
    def jsf_url(self) -> str:
        return (
            "https://srienlinea.sri.gob.ec/comprobantes-electronicos-internet/"
            "pages/consultas/recibidos/comprobantesRecibidos.jsf"
        )

    # ── selectores ────────────────────────────────────────────────────────────

    @property
    def selectors(self) -> dict[str, str]:
        return {
            # login
            "email":             "#usuario",
            "password":          "#password",
            "submit":            "#kc-login",
            # filtros de consulta
            "ano":               'select[id$=":ano"]',
            "mes":               'select[id$=":mes"]',
            "dia":               'select[id$=":dia"]',
            "tipo":              'select[id$=":cmbTipoComprobante"]',
            "consultar":         'button[id$=":btnConsultarSinRe"]',
            # paginación
            "next_page":         ".ui-paginator-next:not(.ui-state-disabled)",
            "first_page":        ".ui-paginator-first:not(.ui-state-disabled)",
        }

    # ── compatibilidad con código legacy (acceso por atributo) ────────────────

    @property
    def selector_ruc(self) -> str:        return self.selectors["email"]
    @property
    def selector_password(self) -> str:   return self.selectors["password"]
    @property
    def selector_submit(self) -> str:     return self.selectors["submit"]
    @property
    def selector_ano(self) -> str:        return self.selectors["ano"]
    @property
    def selector_mes(self) -> str:        return self.selectors["mes"]
    @property
    def selector_dia(self) -> str:        return self.selectors["dia"]
    @property
    def selector_tipo(self) -> str:       return self.selectors["tipo"]
    @property
    def selector_consultar(self) -> str:  return self.selectors["consultar"]
    @property
    def selector_siguiente(self) -> str:  return self.selectors["next_page"]
    @property
    def selector_primera(self) -> str:    return self.selectors["first_page"]

    # ── output ────────────────────────────────────────────────────────────────

    def __init__(self) -> None:
        self._output_base = "output/sri"

    @property
    def output_base(self) -> str:
        return self._output_base

    @output_base.setter
    def output_base(self, value: str) -> None:
        self._output_base = value

    # ── campos de datos ───────────────────────────────────────────────────────

    @property
    def fields(self) -> list[FieldSpec]:
        return [
            FieldSpec("nro",                required=True,  extract_type=ExtractType.COMPUTED),
            FieldSpec("emisor_ruc",         required=True,  extract_type=ExtractType.TABLE_CELL, table_header="RUC"),
            FieldSpec("emisor_razon",       required=True,  extract_type=ExtractType.TABLE_CELL, table_header="Razón Social"),
            FieldSpec("tipo_serie",         required=True,  extract_type=ExtractType.TABLE_CELL, table_header="Tipo"),
            FieldSpec("clave_acceso",       required=True,  extract_type=ExtractType.TABLE_CELL, table_header="Clave"),
            FieldSpec("fecha_autorizacion", required=False, extract_type=ExtractType.TABLE_CELL, table_header="Autorización"),
            FieldSpec("fecha_emision",      required=False, extract_type=ExtractType.TABLE_CELL, table_header="Emisión"),
            FieldSpec("valor_sin_iva",      required=False, extract_type=ExtractType.TABLE_CELL, table_header="Valor sin IVA"),
            FieldSpec("iva",                required=False, extract_type=ExtractType.TABLE_CELL, table_header="IVA"),
            FieldSpec("total",              required=False, extract_type=ExtractType.TABLE_CELL, table_header="Total"),
        ]

    # ── lista de columnas (compatibilidad legacy) ─────────────────────────────

    @property
    def columnas(self) -> list[str]:
        return [f.name for f in self.fields] + ["xml", "pdf", "docs_relacionados"]
