"""Schema del sitio SRI Comprobantes Electrónicos.

No extiende BaseContractSchema porque el SRI no es un sistema de
contratos — es un portal de facturas donde se descargan PDFs.
Usa los mismos módulos de infraestructura (auth, progress, export).
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class SriTipoComprobante:
    valor: str
    label: str
    carpeta: str  # subcarpeta de output


# ── Tipos de comprobante disponibles ────────────────────────────────────────

TIPOS_COMPROBANTE: List[SriTipoComprobante] = [
    SriTipoComprobante('1',  'Factura',                    'Factura'),
    SriTipoComprobante('6',  'Comprobante de Retención',   'Retencion'),
    SriTipoComprobante('5',  'Nota de Crédito',            'NotaCredito'),
    SriTipoComprobante('4',  'Nota de Débito',             'NotaDebito'),
    SriTipoComprobante('2',  'Guía de Remisión',           'GuiaRemision'),
]


@dataclass
class SriSchema:
    """Configuración del portal SRI."""

    # ── URLs ────────────────────────────────────────────────────────────────
    login_url: str = 'https://srienlinea.sri.gob.ec/sri-en-linea/contribuyente/perfil'
    navegacion_url: str = (
        'https://srienlinea.sri.gob.ec/tuportal-internet/'
        'accederAplicacion.jspa?redireccion=57&idGrupo=55'
    )

    # ── Selectores de login ─────────────────────────────────────────────────
    selector_ruc: str = '#usuario'
    selector_password: str = '#password'
    selector_submit: str = '#kc-login'

    # ── Selectores del formulario JSF ───────────────────────────────────────
    selector_ano: str = 'select[id$=":ano"]'
    selector_mes: str = 'select[id$=":mes"]'
    selector_dia: str = 'select[id$=":dia"]'
    selector_tipo: str = 'select[id$=":cmbTipoComprobante"]'
    selector_consultar: str = 'button[id$=":btnBuscar"]'
    selector_siguiente: str = '.ui-paginator-next:not(.ui-state-disabled)'
    selector_info_pagina: str = '.ui-paginator-current'

    # ── Columnas de la tabla de resultados ──────────────────────────────────
    columnas: List[str] = field(default_factory=lambda: [
        'nro',
        'emisor_ruc',
        'emisor_razon',
        'tipo_serie',
        'clave_acceso',
        'fecha_autorizacion',
        'fecha_emision',
        'valor_sin_iva',
        'iva',
        'total',
        'xml',
        'pdf',
        'docs_relacionados',
    ])

    # ── Output ──────────────────────────────────────────────────────────────
    output_base: str = 'output/sri/comprobantes'
