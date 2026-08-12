from abc import ABC, abstractmethod

from webscraper.shared.ports import AuthPort, BrowserPort, ScraperResult


class AbstractScraper(ABC):
    name: str = ""
    label: str = ""
    version: str = "0.1.0"

    def __init__(self, auth: AuthPort | None = None, browser: BrowserPort | None = None):
        self._auth = auth
        self._browser = browser

    @abstractmethod
    async def validate(self) -> bool: ...

    @abstractmethod
    async def search(self, params: dict) -> ScraperResult | None: ...

    async def download(self, items: list[dict]) -> list[str]:
        return []

    async def export(self, items: list[dict], fmt: str = "csv") -> str:
        return ""
