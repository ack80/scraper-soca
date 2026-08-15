import asyncio
import os
from pathlib import Path

from webscraper.scrapers.booking.schema import BookingSchema
from webscraper.shared.auth.booking_auth import BookingAuth
from webscraper.shared.base_scraper import AbstractScraper
from webscraper.shared.config import settings
from webscraper.shared.ports import AuthPort, BrowserPort, ScraperResult


class BookingScraper(AbstractScraper):
    name = "booking"
    label = "Booking.com — Hoteles"
    version = "1.0.0"

    def __init__(self, auth: AuthPort | None = None, browser: BrowserPort | None = None):
        super().__init__(auth=auth, browser=browser)
        self.schema = BookingSchema()
        self._default_auth = BookingAuth()
        self.email: str = ""
        self.password: str = ""

    def _load_creds(self):
        if not self.email or not self.password:
            from dotenv import load_dotenv
            load_dotenv()
            self.email = os.environ.get("BOOKING_EMAIL", "").strip()
            self.password = os.environ.get("BOOKING_PASSWORD", "").strip()

    @property
    def profile_dir(self) -> str:
        return str(Path(settings.profile_dir) / "booking")

    async def _is_logged_in(self, page) -> bool:
        auth = self._auth or self._default_auth
        return await auth.is_authenticated(page)

    async def _login(self, page) -> bool:
        self._load_creds()
        auth = self._auth or self._default_auth
        return await auth.login(page, {"email": self.email, "password": self.password})

    async def validate(self) -> bool:
        return True

    async def search(self, params: dict) -> ScraperResult | None:
        destination = params.get("destination", "")
        checkin = params.get("checkin", "")
        checkout = params.get("checkout", "")

        if not destination:
            return None

        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=self.profile_dir,
                headless=settings.playwright_headless,
                args=[
                    "--no-sandbox",
                    "--disable-blink-features=AutomationControlled",
                    "--disable-session-crashed-bubble",
                    "--disable-infobars",
                ],
                viewport={"width": 1366, "height": 768},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()

            try:
                ok = await self._login(page)
                if not ok:
                    print("  ⚠ Continuando sin login (experiencia no personalizada)")

                await page.goto(self.schema.base_url, wait_until="domcontentloaded")
                await page.wait_for_load_state("networkidle", timeout=30000)
                await asyncio.sleep(2)

                inp = page.locator(self.schema.destination_input).first
                await inp.fill(destination)
                await asyncio.sleep(1)

                if checkin:
                    date_sel = self.schema.checkin_date.format(checkin=checkin)
                    btn = page.locator(self.schema.date_picker_trigger).first
                    if await btn.count() > 0:
                        await btn.click()
                        await asyncio.sleep(1)
                        day = page.locator(date_sel).first
                        if await day.count() > 0:
                            await day.click()
                            await asyncio.sleep(1)

                if checkout:
                    date_sel = self.schema.checkout_date.format(checkout=checkout)
                    day = page.locator(date_sel).first
                    if await day.count() > 0:
                        await day.click()
                        await asyncio.sleep(1)

                btn = page.locator(self.schema.submit_btn).first
                if await btn.count() > 0:
                    await btn.click()
                    await page.wait_for_load_state("networkidle", timeout=30000)
                    await asyncio.sleep(3)

                try:
                    await page.wait_for_selector(self.schema.result_cards, timeout=15000)
                except Exception:
                    print("  ⚠ No se encontraron resultados en el selector esperado")
                    return ScraperResult(
                        source=self.name, data=[], files=[],
                        raw=await page.content())

                await asyncio.sleep(2)

                cards = page.locator(self.schema.result_cards)
                count = await cards.count()
                results = []
                for i in range(min(count, 20)):
                    card = cards.nth(i)
                    title_el = card.locator(self.schema.card_title).first
                    price_el = card.locator(self.schema.card_price).first
                    score_el = card.locator(self.schema.card_score).first

                    title = await title_el.inner_text() if await title_el.count() > 0 else ""
                    price_text = await price_el.inner_text() if await price_el.count() > 0 else ""
                    score = await score_el.inner_text() if await score_el.count() > 0 else ""

                    results.append({
                        "title": title.strip(),
                        "price": price_text.strip(),
                        "score": score.strip(),
                    })

                html = await page.content()

                return ScraperResult(
                    source=self.name,
                    data=results,
                    files=[],
                    raw=html,
                )
            finally:
                await ctx.close()

    async def close(self) -> None:
        pass


# Registrar scraper
from webscraper.scrapers import register  # noqa: E402

register(BookingScraper())
# Registrar scraper
from webscraper.scrapers import register  # noqa: E402

register(BookingScraper())
