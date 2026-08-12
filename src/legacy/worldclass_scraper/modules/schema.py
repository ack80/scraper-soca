"""Definición del contrato abstracto de extracción.

Contiene:
  - FieldSpec: descriptor de un campo a extraer de la página HTML
  - BaseContractSchema: interfaz que cada sitio debe implementar

Principios aplicados:
  - SRP: este módulo solo describe QUÉ extraer, no CÓMO
  - OCP: nuevos sitios extienden BaseContractSchema sin tocar el extractor
  - DIP: ContractExtractor depende de BaseContractSchema, no de implementaciones concretas
"""
from __future__ import annotations

import re
import unicodedata
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


# ── Tipos de extracción soportados ────────────────────────────────────────────

class ExtractType:
    INPUT         = 'input'           # input[placeholder="..."] por índice
    TEXT_REGEX    = 'text_regex'      # regex sobre el texto del body
    COMPUTED      = 'computed'        # JS evaluate personalizado
    COMMENT       = 'comment'         # textarea o tabla de comentarios
    SALDO         = 'saldo'           # bloque Saldo Inicial / Saldo Restante
    FECHA_CREACION = 'fecha_creacion' # patrón especial "Fecha de Creacion"


# ── Descriptor de campo ───────────────────────────────────────────────────────

@dataclass
class FieldSpec:
    """Describe un campo a extraer de la página HTML de un contrato.

    Atributos:
        name:         Nombre de la columna en el CSV/Excel de salida.
        required:     Si True, su ausencia invalida el contrato completo.
        fetch:        Si True, el scraper siempre intenta extraerlo. Si False,
                      el valor lo inyecta el scraper externamente (Sede, Estado_Contrato).
        expected:     Si True, el campo debería estar poblado en la mayoría de contratos.
                      Un campo expected vacío activa el re-procesamiento aunque no sea required.
                      Ejemplo: Comentario — no invalida el contrato, pero si está vacío
                      probablemente hubo un error de extracción.
        extract_type: Cómo extraerlo (ver ExtractType).
        placeholder:  Placeholder del input HTML (extract_type='input').
        index:        Posición cuando hay múltiples inputs con el mismo placeholder.
        pattern:      Regex para extract_type='text_regex'.
        js:           JavaScript personalizado para extract_type='computed'.
        saldo_label:  Etiqueta del bloque para extract_type='saldo'.
        saldo_part:   'cuotas' o 'fecha' para extract_type='saldo'.
    """
    name:         str
    required:     bool  = False
    fetch:        bool  = True
    expected:     bool  = False  # True = casi siempre poblado, vacío sugiere error de extracción
    extract_type: str   = ExtractType.INPUT
    placeholder:  str   = ''
    index:        int   = 0
    pattern:      str   = ''
    js:           str   = ''
    saldo_label:  str   = ''
    saldo_part:   str   = ''


# ── Schema base ───────────────────────────────────────────────────────────────

class BaseContractSchema(ABC):
    """Contrato que todo schema de sitio debe implementar.

    Un schema encapsula TODO lo específico del sitio:
      - URL base y credenciales (leídas del .env)
      - Selectores CSS del formulario de búsqueda
      - Lista de estados y sedes disponibles
      - Campos a extraer con sus descriptores
      - Lógica de normalización de estado y sede

    El extractor, el scraper y los scripts de utilidad
    dependen solo de esta interfaz, nunca de implementaciones concretas.
    """

    # ── identidad del sitio ──────────────────────────────────────────────────

    @property
    @abstractmethod
    def name(self) -> str:
        """Identificador único del sitio. Ej: 'worldclass', 'discovery'."""

    @property
    @abstractmethod
    def base_url(self) -> str:
        """URL raíz del sitio. Ej: 'https://worldclass.systemsoca.com'."""

    @property
    @abstractmethod
    def email(self) -> str:
        """Credencial email leída del .env."""

    @property
    @abstractmethod
    def password(self) -> str:
        """Credencial password leída del .env."""

    # ── configuración del sitio ──────────────────────────────────────────────

    @property
    @abstractmethod
    def estados(self) -> list[str]:
        """Lista de estados disponibles para filtrar."""

    @property
    @abstractmethod
    def sedes(self) -> list[str]:
        """Lista de sedes disponibles para filtrar."""

    @property
    @abstractmethod
    def default_sede(self) -> str:
        """Sede por defecto cuando no se especifica --sede."""

    @property
    @abstractmethod
    def fecha_inicial(self) -> str:
        """Fecha inicial por defecto para el filtro (YYYY-MM-DD)."""

    @property
    @abstractmethod
    def fecha_final(self) -> str:
        """Fecha final por defecto para el filtro (YYYY-MM-DD)."""

    @property
    @abstractmethod
    def selectors(self) -> dict[str, str]:
        """Selectores CSS del formulario de búsqueda y paginación."""

    @property
    @abstractmethod
    def fields(self) -> list[FieldSpec]:
        """Lista ordenada de campos a extraer de cada contrato."""

    @property
    def excel_template(self) -> str:
        """Nombre de archivo Excel. Puede sobreescribirse."""
        return f'contratos_{self.name}_{{SEDE}}_{{ESTADO}}.xlsx'

    @property
    def output_subdir(self) -> str:
        """Subcarpeta dentro de output/ donde se guardan los archivos de este sitio.

        Define la ruta relativa completa desde output/:
          - 'agencias/worldclass' → output/agencias/worldclass/
          - 'ecommerce/tienda-x'  → output/ecommerce/tienda-x/

        El scraper añade sede-slug/ al final. Sin /reports/ — ese nivel se eliminó.
        """
        return self.name  # default: output/<name>/ — sobreescribir en cada schema

    # ── campos required ──────────────────────────────────────────────────────

    def required_fields(self) -> list[str]:
        """Retorna los nombres de los campos obligatorios."""
        return [f.name for f in self.fields if f.required]

    def optional_fields(self) -> list[str]:
        """Retorna los nombres de los campos opcionales."""
        return [f.name for f in self.fields if not f.required]

    def fetchable_fields(self) -> list[str]:
        """Retorna los campos que el scraper debe intentar extraer del HTML."""
        return [f.name for f in self.fields if f.fetch]

    def expected_fields(self) -> list[str]:
        """Retorna campos que deberían estar poblados en la mayoría de contratos.

        Un campo expected vacío en el CSV indica probable error de extracción
        y activa el re-procesamiento, aunque no sea required.
        """
        return [f.name for f in self.fields if f.expected]

    def is_valid(self, data: dict[str, Any]) -> bool:
        """Retorna True si todos los campos required tienen valor."""
        return all(bool(data.get(f)) for f in self.required_fields())

    # ── normalización ────────────────────────────────────────────────────────

    @staticmethod
    def _normalize_text(value: str) -> str:
        if not value:
            return ''
        text = str(value).strip().upper()
        text = unicodedata.normalize('NFKD', text)
        text = ''.join(ch for ch in text if not unicodedata.combining(ch))
        text = re.sub(r'\s+', ' ', text)
        return text

    @abstractmethod
    def normalize_estado(self, estado: str) -> str:
        """Normaliza el valor de estado al canónico del sitio."""

    @abstractmethod
    def normalize_sede(self, sede: str) -> str:
        """Normaliza el valor de sede al canónico del sitio."""

    # ── representación ───────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f'{self.__class__.__name__}('
            f'name={self.name!r}, '
            f'sedes={len(self.sedes)}, '
            f'estados={len(self.estados)}, '
            f'fields={len(self.fields)})'
        )

    def as_site_config(self) -> dict:
        """Exporta el schema al formato dict que espera scraper.main() / SITIOS."""
        return {
            'nombre':         self.name,
            'base_url':       self.base_url,
            'email':          self.email,
            'password':       self.password,
            'excel_template': self.excel_template,
            'sheet_names':    self.estados,
            'estados':        self.estados,
            'sedes':          self.sedes,
            'filtros': {
                'sede':          self.default_sede,
                'fecha_inicial': self.fecha_inicial,
                'fecha_final':   self.fecha_final,
                'estados':       self.estados,
            },
        }
