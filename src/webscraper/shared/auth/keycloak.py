import asyncio

from webscraper.shared.ports import AuthPort


class KeycloakAuth(AuthPort):
    def __init__(self, login_url: str, selector_ruc: str, selector_password: str,
                 selector_submit: str):
        self.login_url = login_url
        self.selector_ruc = selector_ruc
        self.selector_password = selector_password
        self.selector_submit = selector_submit

    async def is_authenticated(self, page) -> bool:
        return "/auth/" not in page.url

    async def login(self, page, creds: dict) -> bool:
        ruc = creds.get("ruc", "")
        password = creds.get("password", "")

        print("  → Autenticando...")
        await page.goto(self.login_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=30000)
        await asyncio.sleep(2)

        if await self.is_authenticated(page):
            print("  ✔ Ya autenticado")
            return True

        await page.fill(self.selector_ruc, ruc)
        await page.fill(self.selector_password, password)
        await page.click(self.selector_submit)

        for _ in range(20):
            await asyncio.sleep(1)
            if await self.is_authenticated(page) and "error=" not in page.url:
                print("  ✔ Autenticado")
                return True

        err = await page.evaluate(
            "() => document.querySelector('.kc-feedback-text')?.textContent"
        )
        print(f"  ✗ Login fallido: {err or 'desconocido'}")
        return False
