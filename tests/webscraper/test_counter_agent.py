import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from webscraper.agents.counter_agent import CounterAgent, Strategy, _deduplicate
from webscraper.scrapers import register
from webscraper.shared.ports import ScraperResult


class FakeScraper:
    name: str
    label: str
    version: str = "0.1.0"

    def __init__(self, name: str, label: str, delay: float = 0, fail: bool = False):
        self.name = name
        self.label = label
        self._delay = delay
        self._fail = fail

    async def validate(self) -> bool:
        return True

    async def search(self, params: dict) -> ScraperResult | None:
        if self._fail:
            return None
        if self._delay:
            await asyncio.sleep(self._delay)
        return ScraperResult(
            source=self.name,
            data=[{"src": self.name, "val": 1}],
            files=[],
            raw=None,
        )


@pytest.fixture(autouse=True)
def setup_scrapers():
    register(FakeScraper("scraper_a", "Scraper A"))
    register(FakeScraper("scraper_b", "Scraper B"))
    register(FakeScraper("scraper_c", "Scraper C", delay=5))
    yield


class TestDeduplicate:
    def test_empty(self):
        assert _deduplicate([]) == []

    def test_no_duplicates(self):
        r1 = ScraperResult(source="a", data=[{"id": 1}], files=[], raw=None)
        r2 = ScraperResult(source="b", data=[{"id": 2}], files=[], raw=None)
        result = _deduplicate([r1, r2])
        assert len(result) == 2

    def test_duplicates(self):
        r1 = ScraperResult(source="a", data=[{"id": 1}], files=[], raw=None)
        r2 = ScraperResult(source="b", data=[{"id": 1}], files=[], raw=None)
        result = _deduplicate([r1, r2])
        assert len(result) == 1


class TestCounterAgent:
    @pytest.mark.asyncio
    async def test_empty_list(self):
        agent = CounterAgent()
        result = await agent.search([])
        assert result is None

    @pytest.mark.asyncio
    async def test_unknown_scrapers(self):
        agent = CounterAgent()
        result = await agent.search(["nonexistent"])
        assert result is None

    @pytest.mark.asyncio
    async def test_strategy_all(self):
        agent = CounterAgent(strategy=Strategy.ALL)
        result = await agent.search(["scraper_a", "scraper_b"])
        assert result is not None
        assert len(result.data) == 2

    @pytest.mark.asyncio
    async def test_strategy_first(self):
        agent = CounterAgent(strategy=Strategy.FIRST)
        result = await agent.search(["scraper_a", "scraper_b", "scraper_c"])
        assert result is not None
        assert len(result.data) == 1

    @pytest.mark.asyncio
    async def test_strategy_first_all_fail(self):
        from webscraper.scrapers import register

        register(FakeScraper("scraper_fail1", "Fail1", fail=True))
        register(FakeScraper("scraper_fail2", "Fail2", fail=True))
        agent = CounterAgent(strategy=Strategy.FIRST)
        result = await agent.search(["scraper_fail1", "scraper_fail2"])
        assert result is None

    @pytest.mark.asyncio
    async def test_strategy_all_some_fail(self):
        from webscraper.scrapers import register

        register(FakeScraper("scraper_ok", "OK"))
        register(FakeScraper("scraper_bad", "BAD", fail=True))
        agent = CounterAgent(strategy=Strategy.ALL)
        result = await agent.search(["scraper_ok", "scraper_bad"])
        assert result is not None
        assert len(result.data) == 1

    @pytest.mark.asyncio
    async def test_strategy_all_all_fail(self):
        from webscraper.scrapers import register

        register(FakeScraper("scraper_bad1", "BAD1", fail=True))
        register(FakeScraper("scraper_bad2", "BAD2", fail=True))
        agent = CounterAgent(strategy=Strategy.ALL)
        result = await agent.search(["scraper_bad1", "scraper_bad2"])
        assert result is None

    @pytest.mark.asyncio
    async def test_timeout(self):
        register(FakeScraper("scraper_slow", "SLOW", delay=10))
        agent = CounterAgent(strategy=Strategy.ALL, timeout=0.1)
        result = await agent.search(["scraper_slow"])
        assert result is None

    @pytest.mark.asyncio
    async def test_custom_params_passed(self):
        agent = CounterAgent(strategy=Strategy.ALL)
        result = await agent.search(["scraper_a", "scraper_b"], params={"custom": True})
        assert result is not None
        assert len(result.data) == 2

    def test_strategy_enum_values(self):
        assert Strategy.FIRST.value == "first"
        assert Strategy.ALL.value == "all"
