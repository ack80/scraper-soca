
from webscraper.shared.ports import BrowserPort


class PlaywrightAdapter(BrowserPort):
    def __init__(self, headless: bool = False, profile_dir: str | None = None):
        self.headless = headless
        self.profile_dir = profile_dir
        self._playwright = None
        self._context = None
        self._page = None

    async def start(self):
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        launch_kwargs = dict(
            headless=self.headless,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        if self.profile_dir:
            self._context = await self._playwright.chromium.launch_persistent_context(
                user_data_dir=self.profile_dir,
                **launch_kwargs,
            )
        else:
            browser = await self._playwright.chromium.launch(**launch_kwargs)
            self._context = await browser.new_context(viewport={"width": 1366, "height": 768})

        if self._context.pages:
            self._page = self._context.pages[0]
        else:
            self._page = await self._context.new_page()

    async def page(self):
        if self._page is None:
            await self.start()
        return self._page

    async def context(self):
        return self._context

    async def close(self):
        if self._context:
            await self._context.close()
        if self._playwright:
            await self._playwright.stop()
