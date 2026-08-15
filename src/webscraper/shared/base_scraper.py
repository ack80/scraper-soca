"""Contrato base para todos los scrapers.

Principio: AbstractScraper define el mínimo contrato posible.
No asume Playwright, no asume browser, no asume autenticación.
Cada scraper concreto declara sus propias dependencias.

Tipos de scrapers soportados sin cambiar esta clase:
  - Browser scraper: usa PlaywrightMixin + AuthPort (SRI, CheapOair, Booking)
  - API scraper: httpx o requests, sin browser (futuro: Expedia API, Amadeus)
  - File scraper: lee CSV, XML, JSON de una fuente externa
  - Hybrid: cualquier combinación
"""
from abc import ABC, abstractmethod

from webscraper.shared.ports import AuthPort, BrowserPort, ScraperResult


class AbstractScraper(ABC):
    """Contrato mínimo que todo scraper debe cumplir.

    Atributos de clase obligatorios:
        name:    identificador único (usado en el registry y en el CLI)
        label:   nombre legible para humanos
        version: semver del scraper
    """

    name: str = ""
    label: str = ""
    version: str = "0.1.0"

    # ── dependencias opcionales ───────────────────────────────────────────────
    # Los scrapers que usen browser o auth los declaran en su propio __init__.
    # AbstractScraper no los impone — un scraper de API REST no necesita ninguno.

    def __init__(
        self,
        auth: AuthPort | None = None,
        browser: BrowserPort | None = None,
    ) -> None:
        # Guardados como privados para que las subclases los ignoren si no los usan.
        self._auth = auth
        self._browser = browser

    # ── contrato obligatorio ──────────────────────────────────────────────────

    @abstractmethod
    async def validate(self) -> bool:
        """Verifica que las credenciales y dependencias están disponibles.

        Debe retornar False (no lanzar excepción) si falta algo.
        El CLI llama a validate() antes de search().
        """

    @abstractmethod
    async def search(self, params: dict) -> ScraperResult | None:
        """Ejecuta la búsqueda y retorna el resultado.

        params: dict libre — cada scraper define su propio schema de parámetros.
        Retorna None si la búsqueda falló completamente.
        Retorna ScraperResult con data=[] si no hubo resultados.
        """

    @abstractmethod
    async def close(self) -> None:
        """Libera recursos (browser, conexiones, sesiones).

        Se llama siempre al terminar, incluso si search() falló.
        Si el scraper no tiene recursos que liberar, implementar como `pass`.
        """

    # ── métodos opcionales (override según necesidad) ─────────────────────────

    async def download(self, items: list[dict]) -> list[str]:
        """Descarga archivos asociados a los items (PDFs, imágenes, etc.).

        Solo los scrapers que generan archivos binarios necesitan sobreescribir esto.
        Retorna lista de rutas locales de los archivos descargados.
        """
        return []

    async def export(self, items: list[dict], fmt: str = "csv") -> str:
        """Exporta los items a un archivo de salida (CSV, JSON, etc.).

        Retorna la ruta del archivo generado, o "" si no se generó nada.
        """
        return ""
