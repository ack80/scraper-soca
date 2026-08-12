import asyncio

from webscraper.shared.ports import AuthPort


class FormAuth(AuthPort):
    def __init__(
        self,
        base_url: str,
        login_path: str = "/login",
        email_sel: str = 'input[type="email"], input#email',
        password_sel: str = 'input[type="password"], input#password',
        submit_sel: str = 'button[type="submit"], input[type="submit"]',
        logged_indicator: str = 'a[href*="/contratos"], a[href*="/logout"]',
    ):
        self.base_url = base_url
        self.login_url = f"{base_url}{login_path}"
        self.email_sel = email_sel
        self.password_sel = password_sel
        self.submit_sel = submit_sel
        self.logged_indicator = logged_indicator

    async def is_authenticated(self, page) -> bool:
        try:
            await page.goto(self.base_url, wait_until="domcontentloaded", timeout=15000)
            await asyncio.sleep(2)
            el = await page.query_selector(self.logged_indicator)
            return el is not None
        except Exception:
            return False

    async def login(self, page, creds: dict) -> bool:
        email = creds.get("email", "")
        password = creds.get("password", "")

        if not email or not password:
            print("  → Sin credenciales. Modo manual.")
            return False

        print(f"  → Navegando a login: {self.login_url}")
        await page.goto(self.login_url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(3)

        if "login" not in page.url.lower():
            print("  ✔ Ya autenticado")
            return True

        email_el = await page.query_selector(self.email_sel)
        if not email_el:
            print("  ✗ No se encontró campo de email")
            return False

        await email_el.fill(email)
        await asyncio.sleep(0.5)

        pw_el = await page.query_selector(self.password_sel)
        if not pw_el:
            print("  ✗ No se encontró campo de contraseña")
            return False

        await pw_el.fill(password)
        await asyncio.sleep(0.5)

        submit_el = await page.query_selector(self.submit_sel)
        if submit_el:
            await submit_el.click()
        else:
            await pw_el.press("Enter")

        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass

        await asyncio.sleep(2)

        if "login" not in page.url.lower():
            print("  ✔ Login exitoso")
            return True

        print("  ⚠ Login fallido. Modo manual.")
        return False
