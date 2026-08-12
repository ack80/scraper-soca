import asyncio
from enum import Enum

from webscraper.scrapers import get
from webscraper.shared.ports import ScraperResult


class Strategy(str, Enum):
    FIRST = "first"
    ALL = "all"


_scraped: dict[str, list[dict]] = {}


def _deduplicate(results: list[ScraperResult]) -> list[dict]:
    seen: set[str] = set()
    merged: list[dict] = []
    for r in results:
        for item in r.data:
            key = str(hash(frozenset(item.items())))
            if key not in seen:
                seen.add(key)
                merged.append(item)
    return merged


class CounterAgent:
    strategy: Strategy
    timeout: float

    def __init__(self, strategy: Strategy = Strategy.ALL, timeout: float = 120.0) -> None:
        self.strategy = strategy
        self.timeout = timeout

    async def search(self, scraper_names: list[str], params: dict | None = None) -> ScraperResult | None:
        if not scraper_names:
            return None

        params = params or {}
        scrapers = [(name, get(name)) for name in scraper_names]
        available = [(name, s) for name, s in scrapers if s is not None]

        if not available:
            return None

        if self.strategy == Strategy.FIRST:
            return await self._search_first(available, params)
        return await self._search_all(available, params)

    async def _search_first(
        self, scrapers: list[tuple[str, object]], params: dict
    ) -> ScraperResult | None:
        tasks = {asyncio.create_task(s.search(params), name=name): name for name, s in scrapers}
        total = len(tasks)

        done, pending = await asyncio.wait(
            tasks.keys(),
            return_when=asyncio.FIRST_COMPLETED,
            timeout=self.timeout,
        )

        for task in done:
            try:
                result = task.result()
                if result and result.data:
                    for t in pending:
                        t.cancel()
                    _scraped[task.get_name()] = result.data
                    return result
            except Exception:
                continue

        for t in pending:
            t.cancel()

        return None

    async def _search_all(
        self, scrapers: list[tuple[str, object]], params: dict
    ) -> ScraperResult | None:
        tasks = [asyncio.create_task(s.search(params), name=name) for name, s in scrapers]

        try:
            done, _ = await asyncio.wait(
                tasks,
                return_when=asyncio.ALL_COMPLETED,
                timeout=self.timeout,
            )
        except Exception:
            for t in tasks:
                if not t.done():
                    t.cancel()
            return None

        results: list[ScraperResult] = []
        for task in done:
            try:
                r = task.result()
                if r:
                    results.append(r)
                    _scraped[task.get_name()] = r.data
            except Exception:
                continue

        if not results:
            return None

        merged = _deduplicate(results)
        sources = [r.source for r in results]
        return ScraperResult(
            source=f"counter({','.join(sources)})",
            data=merged,
            files=list({f for r in results for f in r.files}),
            raw=results,
        )
