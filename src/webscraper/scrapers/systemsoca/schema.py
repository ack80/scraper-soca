"""Schema de Systemsoca — tenants Worldclass y Discovery.

BaseTenant hereda de BaseScraperSchema (shared/schema.py) y añade
lo específico de scrapers multi-tenant: estados, sedes, fechas y
normalización de valores de dominio.

Re-exporta FieldSpec y ExtractType desde shared para que los tenants
existentes no necesiten cambiar sus imports.
"""
from __future__ import annotations

from abc import abstractmethod

# Re-exportar desde shared para compatibilidad con tenants existentes
from webscraper.shared.schema import BaseScraperSchema, ExtractType, FieldSpec

__all__ = ["BaseTenant", "ExtractType", "FieldSpec"]


class BaseTenant(BaseScraperSchema):
    """Schema base para scrapers multi-tenant de Systemsoca.

    Extiende BaseScraperSchema con lo específico de este sistema:
      - estados y sedes disponibles para filtrar
      - rango de fechas por defecto
      - selectores compartidos del formulario de búsqueda
      - normalización de estado y sede

    Cada tenant (Worldclass, Discovery) sobreescribe las propiedades
    abstractas con sus valores específicos.
    """

    # ── credenciales (abstractas — cada tenant lee su .env) ───────────────────

    @property
    @abstractmethod
    def email(self) -> str: ...

    @property
    @abstractmethod
    def password(self) -> str: ...

    # ── configuración del tenant ──────────────────────────────────────────────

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
        """Sede por defecto cuando no se especifica."""

    @property
    @abstractmethod
    def fecha_inicial(self) -> str:
        """Fecha inicial por defecto (YYYY-MM-DD)."""

    @property
    @abstractmethod
    def fecha_final(self) -> str:
        """Fecha final por defecto (YYYY-MM-DD)."""

    # ── selectores compartidos (default válido para todos los tenants) ─────────

    @property
    def selectors(self) -> dict[str, str]:
        return {
            "email":         'input[type="email"], input#email',
            "password":      'input[type="password"], input#password',
            "submit":        'button[type="submit"], input[type="submit"]',
            "sede":          "select#bus_sede",
            "fecha_inicial": "input#bus_f1",
            "fecha_final":   "input#bus_f2",
            "estado":        "select#bus_estado",
            "buscar":        'button[onclick*="buscarXcs"]',
            "contrato_link": 'a[href*="/vercontrato/"]',
        }

    # ── output ────────────────────────────────────────────────────────────────

    @property
    def output_subdir(self) -> str:
        """Subcarpeta de salida dentro de output/. Sobreescribir si se necesita."""
        return self.name

    # ── normalización (abstracta — cada tenant define sus reglas) ─────────────

    @abstractmethod
    def normalize_estado(self, estado: str) -> str:
        """Normaliza el valor de estado al canónico del tenant."""

    @abstractmethod
    def normalize_sede(self, sede: str) -> str:
        """Normaliza el valor de sede al canónico del tenant."""
