import asyncio
import os
from pathlib import Path

from webscraper.scrapers.cheapoair.schema import CheapOairSchema
from webscraper.shared.auth.google_oauth import GoogleOAuth
from webscraper.shared.base_scraper import AbstractScraper
from webscraper.shared.config import settings
from webscraper.shared.ports import AuthPort, BrowserPort, ScraperResult


class CheapOairScraper(AbstractScraper):
    name = "cheapoair"
    label = "CheapOair — Vuelos y Hoteles"
    version = "1.0.0"

    def __init__(self, auth: AuthPort | None = None, browser: BrowserPort | None = None):
        super().__init__(auth=auth, browser=browser)
        self.schema = CheapOairSchema()
        self._default_auth = GoogleOAuth(
            base_url=self.schema.base_url,
            login_url=self.schema.login_url,
            continue_google_sel=self.schema.continue_google,
            logged_indicator_sel=self.schema.logged_indicator,
        )
        self._page = None
        self.email: str = ""
        self.password: str = ""

    # ── helpers ──────────────────────────────────────────────────────

    def _load_creds(self):
        if not self.email or not self.password:
            try:
                from dotenv import load_dotenv
                load_dotenv()
            except ImportError:
                pass
            self.email = os.environ.get("CHEAPOAIR_EMAIL", "").strip()
            self.password = os.environ.get("CHEAPOAIR_PASSWORD", "").strip()

    @property
    def profile_dir(self) -> str:
        return str(Path(settings.profile_dir) / "cheapoair")

    async def _is_logged_in(self, page) -> bool:
        auth = self._auth or self._default_auth
        return await auth.is_authenticated(page)

    # ── login ─────────────────────────────────────────────────────────

    async def _login(self, page) -> bool:
        self._load_creds()
        auth = self._auth or self._default_auth
        return await auth.login(page, {"email": self.email, "password": self.password})

    # ── AbstractScraper interface ─────────────────────────────────────

    async def validate(self) -> bool:
        self._load_creds()

        if not os.path.isdir(self.profile_dir):
            print("  ✗ Perfil no encontrado. Ejecutá primero --init")
            return False

        files = os.listdir(self.profile_dir)
        if not files:
            print("  ✗ Perfil vacío. Ejecutá primero --init")
            return False

        return True

    async def search(self, params: dict) -> ScraperResult | None:
        if self._browser:
            return await self._search_with_page(params, await self._browser.page())

        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=self.profile_dir,
                headless=settings.playwright_headless,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
                viewport={"width": 1366, "height": 768},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()
            result = await self._search_with_page(params, page)
            await ctx.close()
            return result

    async def _search_with_page(self, params: dict, page) -> ScraperResult | None:
        origin = params.get("origin", "")
        destination = params.get("destination", "")
        depart = params.get("depart_date", "")
        return_date = params.get("return_date", "")

        await page.goto(self.schema.base_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=30000)
        await asyncio.sleep(2)

        if not await self._is_logged_in(page):
            print("  ⚠ No hay sesión activa — intentando recuperar...")
            await page.goto(self.schema.login_url, wait_until="domcontentloaded")
            await page.wait_for_load_state("networkidle", timeout=30000)
            await asyncio.sleep(3)
            if not await self._is_logged_in(page):
                print("  ✗ Sesión expirada. Ejecutá --init para reautenticar")
                return None

        print("  ✔ Sesión OK, buscando vuelos...")
        await page.goto(self.schema.base_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=15000)
        await asyncio.sleep(1)

        if origin:
            inp = page.locator(self.schema.origin_input).first
            await inp.fill(origin)
            await asyncio.sleep(1)

        if destination:
            inp = page.locator(self.schema.destination_input).first
            await inp.fill(destination)
            await asyncio.sleep(1)

        if depart:
            inp = page.locator(self.schema.depart_date).first
            await inp.fill(depart)
            await asyncio.sleep(1)

        if return_date:
            inp = page.locator(self.schema.return_date).first
            await inp.fill(return_date)
            await asyncio.sleep(1)

        btn = page.locator(self.schema.search_btn).first
        if await btn.count() > 0:
            await btn.click()
            await page.wait_for_load_state("networkidle", timeout=30000)
            await asyncio.sleep(3)

        print(f"  ✔ Búsqueda completada. URL: {page.url}")
        html = await page.content()

        return ScraperResult(
            source=self.name,
            data=[{"url": page.url, "title": await page.title()}],
            files=[],
            raw=html,
        )

    async def close(self) -> None:
        pass


# Registrar scraper
from webscraper.scrapers import register  # noqa: E402

register(CheapOairScraper())
