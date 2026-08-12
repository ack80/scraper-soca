import asyncio

from webscraper.shared.auth.google import login_with_google
from webscraper.shared.ports import AuthPort


class BookingAuth(AuthPort):
    def __init__(self):
        self.base_url = "https://www.booking.com"
        self.signin_btn_sel = '[data-testid="header-sign-in-button"]'
        self.dismiss_sel = 'button[aria-label="Dismiss sign-in info."]'
        self.google_sel = 'a[href*="/social/consent/google"]'
        self.logged_indicator = (
            '[data-testid="header-profile"], '
            '[data-testid="profile-menu-trigger"]'
        )

    async def is_authenticated(self, page) -> bool:
        try:
            el = await page.query_selector(self.logged_indicator)
            return el is not None
        except Exception:
            return False

    async def _dismiss_overlay(self, page):
        try:
            btn = page.locator(self.dismiss_sel).first
            if await btn.count() > 0 and await btn.is_visible():
                await btn.click()
                await asyncio.sleep(1)
        except Exception:
            pass

    async def login(self, page, creds: dict) -> bool:
        email = creds.get("email", "")
        password = creds.get("password", "")

        print("  → Navegando a Booking.com...")
        await page.goto(self.base_url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(5)

        await self._dismiss_overlay(page)

        if not email or not password:
            print("  → Sin credenciales en .env. Modo manual.")
            return False

        if await self.is_authenticated(page):
            print("  ✔ Ya autenticado")
            return True

        try:
            await page.wait_for_selector(self.signin_btn_sel, timeout=15000)
        except Exception:
            print("  ✗ No se encontró botón 'Sign in' en el homepage")
            return False

        await page.locator(self.signin_btn_sel).first.click()
        await asyncio.sleep(5)

        if await self.is_authenticated(page):
            print("  ✔ Ya autenticado")
            return True

        google_link = page.locator(self.google_sel).first
        for _ in range(15):
            if await google_link.count() > 0:
                break
            await asyncio.sleep(1)
        else:
            print("  ✗ No se encontró link de Google social sign-in")
            return False

        google_popup_future = asyncio.get_event_loop().create_future()

        def on_popup(popup):
            if not google_popup_future.done():
                google_popup_future.set_result(popup)

        page.on("popup", on_popup)

        await google_link.click()

        try:
            popup = await asyncio.wait_for(google_popup_future, timeout=15)
            print("  ✔ Popup de Google detectado")
            await popup.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(3)
        except TimeoutError:
            print("  ✗ No se abrió popup de Google")
            page.remove_listener("popup", on_popup)
            return False

        ok = await login_with_google(popup, email, password)
        if ok:
            await asyncio.sleep(5)
            if await self.is_authenticated(page):
                print("  ✔ Sesión iniciada con Google en Booking")
                return True

            await page.goto(self.base_url, wait_until="domcontentloaded")
            await asyncio.sleep(3)
            if await self.is_authenticated(page):
                print("  ✔ Sesión iniciada con Google en Booking")
                return True

        print("  ⚠ Login automático no completado. Modo manual.")
        return False
