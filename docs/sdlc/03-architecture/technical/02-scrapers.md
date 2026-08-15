# Design — Scrapers

## AbstractScraper

```python
class AbstractScraper(ABC):
    name: str = ""
    label: str = ""
    version: str = "0.1.0"

    @abstractmethod
    async def validate(self) -> bool: ...

    @abstractmethod
    async def search(self, params: dict) -> Optional[ScraperResult]: ...

    async def download(self, items: list[dict]) -> list[str]:
        return []

    async def export(self, items: list[dict], fmt: str = "csv") -> str:
        return ""
```

## Registro automático

Cada scraper se autoregistra al ser importado:

```python
# scraper.py (final del archivo)
from webscraper.scrapers import register
register(CheapOairScraper())
```

En `scrapers/__init__.py` se importan explícitamente:

```python
import webscraper.scrapers.sri.scraper
import webscraper.scrapers.sri.api
import webscraper.scrapers.cheapoair.scraper
import webscraper.scrapers.cheapoair.api
```

## Router automático

Cada `api.py` registra su router:

```python
from webscraper.scrapers import register_router

router = APIRouter(prefix="/cheapoair", tags=["cheapoair"])
register_router(router)
```

La app principal los descubre con `get_routers()`.
