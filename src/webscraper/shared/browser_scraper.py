"""BrowserScraper — clase intermedia para scrapers que usan Playwright.

Hereda de AbstractScraper y añade el boilerplate común a todos los scrapers
que necesitan un navegador Chrome con perfil persistente.

Jerarquía:
    AbstractScraper          ← contrato mínimo (validate, search, close)
        └── BrowserScraper   ← boilerplate Playwright (este archivo)
                ├── SriScraper
                ├── CheapOairScraper
                ├── BookingScraper
                └── SystemsocaScraper

Un scraper que NO necesita browser hereda directamente de AbstractScraper.
"""
from __future__ import annotations

import os
from pathlib import Path

from webscraper.shared.base_scraper import AbstractScraper
from webscraper.shared.config import settings
from webscraper.shared.ports import AuthPort, BrowserPort


class BrowserScraper(AbstractScraper):
    """Clase base para scrapers que usan Playwright con perfil Chrome persistente.

    Provee:
      - Gestión del ciclo de vida de Playwright (start/close)
      - Perfil Chrome por scraper en settings.profile_dir/<profile_name>/
      - Patrón login via AuthPort con fallback a _default_auth
      - _load_creds(): carga credenciales desde .env si no están seteadas
      - profile_dir: propiedad con la ruta al perfil Chrome
    """

    # nombre de subcarpeta del perfil Chrome — sobreescribir en cada subclase
    profile_name: str = ""

    # args comunes de Chrome para todos los scrapers
    _CHROME_ARGS: list[str] = [
        "--no-sandbox",
        "--disable-blink-features=AutomationControlled",
        "--disable-session-crashed-bubble",
        "--disable-infobars",
    ]

    def __init__(
        self,
        auth: AuthPort | None = None,
        browser: BrowserPort | None = None,
    ) -> None:
        super().__init__(auth=auth, browser=browser)
        self._page = None
        self._ctx = None
        self._playwright = None
        self._default_auth: AuthPort | None = None  # cada subclase lo asigna
        self.email: str = ""
        self.password: str = ""

    # ── perfil Chrome ─────────────────────────────────────────────────────────

    @property
    def profile_dir(self) -> str:
        """Ruta al perfil Chrome persistente de este scraper."""
        name = self.profile_name or self.name
        return str(Path(settings.profile_dir) / name)

    def profile_exists(self) -> bool:
        """Retorna True si el perfil Chrome existe y no está vacío."""
        d = self.profile_dir
        return os.path.isdir(d) and bool(os.listdir(d))

    # ── credenciales ──────────────────────────────────────────────────────────

    def _load_creds(self) -> None:
        """Carga credenciales desde .env si no están ya seteadas en la instancia.

        Las subclases pueden sobreescribir para leer variables con distinto nombre.
        Por defecto lee {NAME}_EMAIL y {NAME}_PASSWORD donde NAME = self.name.upper().
        """
        if self.email and self.password:
            return
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        prefix = self.name.upper()
        self.email = os.environ.get(f"{prefix}_EMAIL", "").strip()
        self.password = os.environ.get(f"{prefix}_PASSWORD", "").strip()

    # ── auth ──────────────────────────────────────────────────────────────────

    def _get_auth(self) -> AuthPort | None:
        return self._auth or self._default_auth

    async def _is_logged_in(self, page) -> bool:
        auth = self._get_auth()
        if not auth:
            return False
        return await auth.is_authenticated(page)

    async def _login(self, page) -> bool:
        """Ejecuta el login. Sobreescribir si el scraper necesita lógica especial."""
        self._load_creds()
        auth = self._get_auth()
        if not auth:
            return False
        return await auth.login(page, {"email": self.email, "password": self.password})

    # ── ciclo de vida del browser ─────────────────────────────────────────────

    async def _launch_context(self):
        """Lanza un contexto Playwright con perfil persistente.

        Retorna (playwright, context, page).
        """
        from playwright.async_api import async_playwright

        playwright = await async_playwright().start()
        ctx = await playwright.chromium.launch_persistent_context(
            user_data_dir=self.profile_dir,
            headless=settings.playwright_headless,
            args=self._CHROME_ARGS,
            viewport={"width": 1366, "height": 768},
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        return playwright, ctx, page

    async def close(self) -> None:
        """Cierra el contexto y playwright si están abiertos."""
        if self._ctx:
            try:
                await self._ctx.close()
            except Exception:
                pass
            self._ctx = None
        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
            self._playwright = None

    # ── validate base ─────────────────────────────────────────────────────────

    async def validate(self) -> bool:
        """Verifica que el perfil Chrome existe. Sobreescribir para añadir más checks."""
        if not self.profile_exists():
            print(f"  ✗ Perfil Chrome no encontrado: {self.profile_dir}")
            print(f"  → Ejecuta: uv run python -m webscraper.scrapers.{self.name}.cli --init")
            return False
        return True
