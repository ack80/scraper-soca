"""Registry de schemas disponibles.

Para añadir un nuevo sitio:
  1. Crear schemas/<nombre>.py con la clase que extiende BaseContractSchema
  2. Importarla aquí y registrarla en REGISTRY

El CLI, el scraper y los scripts de utilidad leen REGISTRY —
nunca necesitan saber qué sitios existen de antemano.
"""
from __future__ import annotations

from worldclass_scraper.schemas.worldclass import WorldclassSchema
from worldclass_scraper.schemas.discovery import DiscoverySchema
from worldclass_scraper.modules.schema import BaseContractSchema

# ── Registry principal ────────────────────────────────────────────────────────
# Clave: nombre del sitio (usado en --mode y como nombre de carpeta de output)
# Valor: instancia del schema

REGISTRY: dict[str, BaseContractSchema] = {
    'worldclass': WorldclassSchema(),
    'discovery':  DiscoverySchema(),
}


def get_schema(name: str) -> BaseContractSchema:
    """Retorna el schema por nombre. Lanza KeyError si no existe."""
    if name not in REGISTRY:
        available = ', '.join(REGISTRY.keys())
        raise KeyError(f"Schema '{name}' no registrado. Disponibles: {available}")
    return REGISTRY[name]


def registered_names() -> list[str]:
    """Lista de nombres de sitios registrados."""
    return list(REGISTRY.keys())
