import os

from webscraper.scrapers.systemsoca.schema import BaseTenant, ExtractType, FieldSpec


class WorldclassTenant(BaseTenant):
    @property
    def name(self) -> str:
        return "worldclass"

    @property
    def base_url(self) -> str:
        return os.getenv("WORLDCLASS_BASE_URL", "https://worldclass.systemsoca.com")

    @property
    def email(self) -> str:
        return os.getenv("WORLDCLASS_EMAIL", "")

    @property
    def password(self) -> str:
        return os.getenv("WORLDCLASS_PASSWORD", "")

    @property
    def estados(self) -> list[str]:
        raw = os.getenv("WORLDCLASS_ESTADOS", "CASH,PROCE,CERO,GASTO LEGAL,SEPARACION,PEDDING")
        return [s.strip() for s in raw.split(",") if s.strip()]

    @property
    def sedes(self) -> list[str]:
        raw = os.getenv(
            "WORLDCLASS_SEDES",
            "WC - Santo domingo,WC- - Guayaquil,WCG - GUAYAQUIL,"
            "WN - worldclass norte,OCN - NASELLORIL,WCS - OCT HOTELS,"
            "WCQ - Los cuates,WCU - RESTAURANTE",
        )
        return [s.strip() for s in raw.split(",") if s.strip()]

    @property
    def default_sede(self) -> str:
        return os.getenv("WORLDCLASS_SEDE", "WCG - GUAYAQUIL")

    @property
    def fecha_inicial(self) -> str:
        return os.getenv("WORLDCLASS_FECHA_INICIAL", "2023-01-01")

    @property
    def fecha_final(self) -> str:
        return os.getenv("WORLDCLASS_FECHA_FINAL", "2026-12-31")

    @property
    def fields(self) -> list[FieldSpec]:
        return [
            FieldSpec("Numero_Contrato", required=True, fetch=True, extract_type=ExtractType.COMPUTED),
            FieldSpec("Fecha_Creacion", required=True, fetch=True, extract_type=ExtractType.FECHA_CREACION),
            FieldSpec("Sede", required=True, fetch=False, extract_type=ExtractType.COMPUTED),
            FieldSpec("Estado_Contrato", required=True, fetch=False, extract_type=ExtractType.COMPUTED),
            FieldSpec("Nombre_Titular", required=True, fetch=True, extract_type=ExtractType.INPUT, placeholder="Nombre", index=0),
            FieldSpec("Apellido_Titular", required=True, fetch=True, extract_type=ExtractType.INPUT, placeholder="Apellido", index=0),
            FieldSpec("Cedula_Titular", required=True, fetch=True, extract_type=ExtractType.INPUT, placeholder="Cedula", index=0),
            FieldSpec("Celular_Titular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="Celular", index=0),
            FieldSpec("Email_Titular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="eMail", index=0),
            FieldSpec("Nombre_Cotitular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="Nombre", index=1),
            FieldSpec("Apellido_Cotitular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="Apellido", index=1),
            FieldSpec("Cedula_Cotitular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="Cedula", index=1),
            FieldSpec("Celular_Cotitular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="Celular", index=1),
            FieldSpec("Email_Cotitular", required=False, fetch=True, extract_type=ExtractType.INPUT, placeholder="eMail", index=1),
            FieldSpec("Valor_Contrato", required=False, fetch=True, extract_type=ExtractType.TEXT_REGEX,
                      pattern=r"Valor\s*(?:del\s*contrato)?[:\s]+\$?\s*([0-9,\.]+)"),
            FieldSpec("Cuota_Inicial", required=False, fetch=True, extract_type=ExtractType.COMPUTED),
            FieldSpec("Pago_Inicial", required=False, fetch=True, extract_type=ExtractType.TEXT_REGEX,
                      pattern=r"Total:\s*\$?\s*([0-9,\.]+)"),
            FieldSpec("Cuotas_Saldo_Inicial", required=False, fetch=True, extract_type=ExtractType.SALDO, saldo_label="Saldo Inicial", saldo_part="cuotas"),
            FieldSpec("Fecha_Primer_Pago_Inicial", required=False, fetch=True, extract_type=ExtractType.SALDO, saldo_label="Saldo Inicial", saldo_part="fecha"),
            FieldSpec("Cuotas_Saldo_Restante", required=False, fetch=True, extract_type=ExtractType.SALDO, saldo_label="Saldo Restante", saldo_part="cuotas"),
            FieldSpec("Fecha_Primer_Pago_Restante", required=False, fetch=True, extract_type=ExtractType.SALDO, saldo_label="Saldo Restante", saldo_part="fecha"),
            FieldSpec("Comentario", required=False, fetch=True, expected=True, extract_type=ExtractType.COMMENT),
        ]

    def normalize_estado(self, estado: str) -> str:
        normalized = self._normalize_text(estado)
        mapping = {
            "PROCESO": "PROCE", "PROCE.": "PROCE", "PROCE": "PROCE", "PROCES": "PROCE",
            "CASH": "CASH", "EFECTIVO": "CASH",
            "CERO": "CERO", "ZERO": "CERO",
            "GASTOLEGAL": "GASTO LEGAL", "GASTO LEGAL": "GASTO LEGAL", "GASTO": "GASTO LEGAL",
            "SEPARACION": "SEPARACION",
            "PEDDING": "PEDDING", "PENDING": "PEDDING", "PENDIENTE": "PEDDING",
        }
        return mapping.get(normalized, normalized)

    def normalize_sede(self, sede: str) -> str:
        normalized = self._normalize_text(sede)
        if not normalized:
            return ""
        prefixes = {
            "WCG": "WCG - GUAYAQUIL", "WC-": "WC- - GUAYAQUIL",
            "WN": "WN - WORLDCLASS NORTE", "OCN": "OCN - NASELLORIL",
            "WCS": "WCS - OCT HOTELS", "WCQ": "WCQ - LOS CUATES",
            "WCU": "WCU - RESTAURANTE",
        }
        for prefix, canonical in prefixes.items():
            if normalized.startswith(prefix):
                return canonical
        if normalized.startswith("WC ") and "SANTO DOMINGO" in normalized:
            return "WC - SANTO DOMINGO"
        return normalized
