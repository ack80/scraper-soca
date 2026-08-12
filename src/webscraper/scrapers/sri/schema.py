from dataclasses import dataclass, field


@dataclass
class SriTipoComprobante:
    valor: str
    label: str
    carpeta: str


TIPOS_COMPROBANTE: list[SriTipoComprobante] = [
    SriTipoComprobante('1',  'Factura',                    'Factura'),
    SriTipoComprobante('6',  'Comprobante de Retención',   'Retencion'),
    SriTipoComprobante('5',  'Nota de Crédito',            'NotaCredito'),
    SriTipoComprobante('4',  'Nota de Débito',             'NotaDebito'),
    SriTipoComprobante('2',  'Guía de Remisión',           'GuiaRemision'),
]


@dataclass
class SriSchema:
    login_url: str = 'https://srienlinea.sri.gob.ec/sri-en-linea/contribuyente/perfil'
    navegacion_url: str = (
        'https://srienlinea.sri.gob.ec/tuportal-internet/'
        'accederAplicacion.jspa?redireccion=57&idGrupo=55'
    )
    jsf_url: str = (
        'https://srienlinea.sri.gob.ec/comprobantes-electronicos-internet/'
        'pages/consultas/recibidos/comprobantesRecibidos.jsf'
    )

    selector_ruc: str = '#usuario'
    selector_password: str = '#password'
    selector_submit: str = '#kc-login'

    selector_ano: str = 'select[id$=":ano"]'
    selector_mes: str = 'select[id$=":mes"]'
    selector_dia: str = 'select[id$=":dia"]'
    selector_tipo: str = 'select[id$=":cmbTipoComprobante"]'
    selector_consultar: str = 'button[id$=":btnConsultarSinRe"]'
    selector_siguiente: str = '.ui-paginator-next:not(.ui-state-disabled)'
    selector_primera: str = '.ui-paginator-first:not(.ui-state-disabled)'

    columnas: list[str] = field(default_factory=lambda: [
        'nro', 'emisor_ruc', 'emisor_razon', 'tipo_serie',
        'clave_acceso', 'fecha_autorizacion', 'fecha_emision',
        'valor_sin_iva', 'iva', 'total', 'xml', 'pdf', 'docs_relacionados',
    ])

    output_base: str = 'output/sri'
