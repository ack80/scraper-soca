from webscraper.shared.base_scraper import AbstractScraper

_registry: dict[str, AbstractScraper] = {}
_routers: list = []


def register(scraper: AbstractScraper):
    _registry[scraper.name] = scraper


def get(name: str) -> AbstractScraper | None:
    return _registry.get(name)


def all() -> list[AbstractScraper]:
    return list(_registry.values())


get_all_scrapers = all


def register_router(router):
    _routers.append(router)


def get_routers():
    return list(_routers)


# ── Importar scrapers conocidos (se registran automáticamente) ──
import webscraper.scrapers.booking.api  # noqa: F401, E402
import webscraper.scrapers.booking.scraper  # noqa: F401, E402
import webscraper.scrapers.cheapoair.api  # noqa: F401, E402
import webscraper.scrapers.cheapoair.scraper  # noqa: F401, E402
import webscraper.scrapers.flights.api  # noqa: F401, E402
import webscraper.scrapers.sri.api  # noqa: F401, E402
import webscraper.scrapers.sri.scraper  # noqa: F401, E402
import webscraper.scrapers.systemsoca.api  # noqa: F401, E402
import webscraper.scrapers.systemsoca.scraper  # noqa: F401, E402
