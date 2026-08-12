import asyncio

from webscraper.shared.auth.google import login_with_google
from webscraper.shared.ports import AuthPort


class GoogleOAuth(AuthPort):
    def __init__(self, base_url: str, login_url: str, continue_google_sel: str,
                 logged_indicator_sel: str):
        self.base_url = base_url
        self.login_url = login_url
        self.continue_google_sel = continue_google_sel
        self.logged_indicator_sel = logged_indicator_sel

    async def is_authenticated(self, page) -> bool:
        try:
            el = await page.query_selector(self.logged_indicator_sel)
            return el is not None
        except Exception:
            return False

    async def login(self, page, creds: dict) -> bool:
        email = creds.get("email", "")
        password = creds.get("password", "")

        print("  → Navegando a CheapOair...")
        await page.goto(self.base_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=30000)
        await asyncio.sleep(2)

        if await self.is_authenticated(page):
            print("  ✔ Sesión activa detectada")
            return True

        print("  → Abriendo página de login...")
        await page.goto(self.login_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=30000)
        await asyncio.sleep(2)

        if await self.is_authenticated(page):
            print("  ✔ Sesión activa detectada")
            return True

        if not email or not password:
            print("  → Sin credenciales en .env. Modo manual.")
            print("    Hacé clic en 'Continue with Google' en el navegador")
            return False

        btn = page.locator(self.continue_google_sel).first
        if await btn.count() == 0:
            print("  ✗ No se encontró botón 'Continue with Google'")
            return False
        await btn.click()

        ok = await login_with_google(page, email, password)
        if ok:
            for _ in range(15):
                await asyncio.sleep(1)
                if await self.is_authenticated(page):
                    print("  ✔ Sesión iniciada con Google")
                    return True
                if "cheapoair" in page.url and "/login" not in page.url:
                    await page.goto(self.base_url, wait_until="domcontentloaded")
                    await page.wait_for_load_state("networkidle", timeout=15000)
                    if await self.is_authenticated(page):
                        print("  ✔ Sesión iniciada con Google")
                        return True

        print("  ⚠ Login automático no completado. Modo manual.")
        print("    Completá el login en el navegador y presioná Enter")
        return False
