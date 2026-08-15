"""Schema base unificado para todos los scrapers.

Contiene:
  - ExtractType: constantes de tipo de extracción
  - FieldSpec: descriptor de un campo a extraer
  - BaseScraperSchema: contrato base que todo schema de scraper debe cumplir

Jerarquía:
    BaseScraperSchema          ← contrato mínimo (este archivo)
        ├── SriSchema          ← sri/schema.py
        ├── CheapOairSchema    ← cheapoair/schema.py
        ├── BookingSchema      ← booking/schema.py
        └── BaseTenant         ← systemsoca/schema.py (multi-tenant)
                ├── WorldclassTenant
                └── DiscoveryTenant

Principio: el schema define QUÉ y DÓNDE. El scraper define CÓMO.
"""
from __future__ import annotations

import re
import unicodedata
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


# ── Tipos de extracción ───────────────────────────────────────────────────────

class ExtractType:
    """Constantes para el tipo de extracción de cada campo."""
    INPUT          = "input"           # input[placeholder="..."] por índice
    TEXT_REGEX     = "text_regex"      # regex sobre el body text
    COMPUTED       = "computed"        # valor inyectado por el scraper
    COMMENT        = "comment"         # textarea o tabla de comentarios
    SALDO          = "saldo"           # bloque Saldo Inicial / Saldo Restante
    FECHA_CREACION = "fecha_creacion"  # patrón "Fecha de Creacion: DD DE MES DE YYYY"
    CSS_TEXT       = "css_text"        # textContent de un selector CSS
    CSS_ATTR       = "css_attr"        # atributo de un elemento CSS
    TABLE_CELL     = "table_cell"      # celda de una tabla por cabecera


# ── Descriptor de campo ───────────────────────────────────────────────────────

@dataclass
class FieldSpec:
    """Describe un campo a extraer de la página HTML.

    Atributos:
        name:         Nombre de la columna en el CSV/output.
        required:     Si True, su ausencia invalida el resultado completo.
        fetch:        Si True, el scraper siempre intenta extraerlo.
                      Si False, el valor lo inyecta el scraper externamente.
        expected:     Si True, debería estar casi siempre poblado.
                      Un campo expected vacío sugiere error de extracción.
        extract_type: Cómo extraerlo (ver ExtractType).
        placeholder:  Placeholder del input HTML (extract_type=INPUT).
        index:        Posición cuando hay múltiples inputs con el mismo placeholder.
        pattern:      Regex de captura (extract_type=TEXT_REGEX).
        css_selector: Selector CSS (extract_type=CSS_TEXT o CSS_ATTR).
        css_attr:     Atributo a extraer (extract_type=CSS_ATTR).
        table_header: Cabecera de columna (extract_type=TABLE_CELL).
        js:           JavaScript personalizado (extract_type=COMPUTED, si se necesita JS).
        saldo_label:  Etiqueta del bloque (extract_type=SALDO).
        saldo_part:   'cuotas' o 'fecha' (extract_type=SALDO).
    """
    name:          str
    required:      bool = False
    fetch:         bool = True
    expected:      bool = False
    extract_type:  str  = ExtractType.INPUT
    placeholder:   str  = ""
    index:         int  = 0
    pattern:       str  = ""
    css_selector:  str  = ""
    css_attr:      str  = ""
    table_header:  str  = ""
    js:            str  = ""
    saldo_label:   str  = ""
    saldo_part:    str  = ""


# ── Schema base ───────────────────────────────────────────────────────────────

class BaseScraperSchema(ABC):
    """Contrato base que todo schema de scraper debe cumplir.

    Cada scraper tiene su propio schema que define:
      - name:       identificador único del scraper/sitio
      - base_url:   URL raíz
      - selectors:  CSS selectors como dict (navegación y extracción)
      - fields:     lista de FieldSpec que describe qué datos extraer
      - email/password: credenciales (opcionales — solo si el scraper tiene login)
      - normalize_result(): normalización de valores extraídos (opcional)

    Los scrapers sin datos estructurados (e.g. un scraper de monitoreo de precios)
    pueden retornar `fields = []` y manejar la extracción directamente en el scraper.
    """

    # ── identidad (obligatorio) ───────────────────────────────────────────────

    @property
    @abstractmethod
    def name(self) -> str:
        """Identificador único. Debe coincidir con el nombre de la carpeta del scraper."""

    @property
    @abstractmethod
    def base_url(self) -> str:
        """URL raíz del sitio."""

    # ── navegación y selectores (obligatorio) ─────────────────────────────────

    @property
    @abstractmethod
    def selectors(self) -> dict[str, str]:
        """CSS selectors usados por el scraper para navegar y extraer.

        Convención de claves:
          login/auth:  'email', 'password', 'submit', 'logged_indicator'
          búsqueda:    'search_input', 'search_btn', 'results'
          paginación:  'next_page', 'first_page'
          específicos: cualquier nombre descriptivo
        """

    # ── credenciales (opcional) ───────────────────────────────────────────────

    @property
    def email(self) -> str:
        """Email/usuario de login. Sobreescribir si el scraper requiere auth."""
        return ""

    @property
    def password(self) -> str:
        """Password de login. Sobreescribir si el scraper requiere auth."""
        return ""

    # ── datos a extraer (opcional) ────────────────────────────────────────────

    @property
    def fields(self) -> list[FieldSpec]:
        """Campos a extraer de cada ítem.

        Retorna lista vacía por defecto — scrapers sin extracción estructurada
        manejan sus propios datos directamente en el scraper.
        """
        return []

    # ── métodos utilitarios ───────────────────────────────────────────────────

    def required_fields(self) -> list[str]:
        """Nombres de campos obligatorios."""
        return [f.name for f in self.fields if f.required]

    def optional_fields(self) -> list[str]:
        """Nombres de campos opcionales."""
        return [f.name for f in self.fields if not f.required]

    def fetchable_fields(self) -> list[str]:
        """Campos que el scraper debe intentar extraer del HTML."""
        return [f.name for f in self.fields if f.fetch]

    def expected_fields(self) -> list[str]:
        """Campos que deberían estar casi siempre poblados."""
        return [f.name for f in self.fields if f.expected]

    def is_valid(self, data: dict[str, Any]) -> bool:
        """Retorna True si todos los campos required tienen valor."""
        return all(bool(data.get(f)) for f in self.required_fields())

    # ── normalización (opcional) ──────────────────────────────────────────────

    @staticmethod
    def _normalize_text(value: str) -> str:
        """Strip + upper + NFKD unicode + colapso de espacios."""
        if not value:
            return ""
        text = str(value).strip().upper()
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        return re.sub(r"\s+", " ", text)

    def normalize_result(self, data: dict[str, Any]) -> dict[str, Any]:
        """Normaliza un resultado extraído. Sobreescribir para lógica específica."""
        return data

    # ── representación ────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"name={self.name!r}, "
            f"fields={len(self.fields)})"
        )
