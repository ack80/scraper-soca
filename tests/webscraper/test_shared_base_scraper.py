import pytest
from webscraper.shared.base_scraper import AbstractScraper
from webscraper.shared.ports import ScraperResult


class ConcreteScraper(AbstractScraper):
    name = "test"
    label = "Test Scraper"
    version = "1.0.0"

    async def validate(self) -> bool:
        return True

    async def search(self, params: dict) -> ScraperResult | None:
        return ScraperResult(source="test", data=[], files=[], raw=None)

    async def close(self) -> None:
        pass


@pytest.mark.asyncio
async def test_validate():
    s = ConcreteScraper()
    assert await s.validate() is True


@pytest.mark.asyncio
async def test_search():
    s = ConcreteScraper()
    r = await s.search({})
    assert r is not None
    assert r.source == "test"


@pytest.mark.asyncio
async def test_default_download():
    s = ConcreteScraper()
    assert await s.download([]) == []


@pytest.mark.asyncio
async def test_default_export():
    s = ConcreteScraper()
    assert await s.export([]) == ""
