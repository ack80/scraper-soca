# WebScraper — Shared

Código compartido entre scrapers, agents y adapters.

## Puertos (ports.py)

Interfaces abstractas que los adapters implementan:

```python
@dataclass
class ScraperResult:
    source: str
    data: list[dict]
    files: list[str]
    raw: Any

class DatabasePort(ABC):
    async def save(self, collection: str, data: dict) -> Any
    async def save_many(self, collection: str, data: list[dict]) -> int
    async def query(self, collection: str, filters: dict) -> list[dict]
    async def close(self)

class NotifierPort(ABC):
    async def send(self, to: str, subject: str, body: str) -> bool

class BrowserPort(ABC):
    async def page(self) -> Any
    async def close(self)
```

## AbstractScraper (base_scraper.py)

```python
class AbstractScraper(ABC):
    name: str = ""
    label: str = ""
    version: str = "0.1.0"
    async def validate(self) -> bool
    async def search(self, params: dict) -> Optional[ScraperResult]
    async def download(self, items: list[dict]) -> list[str]
    async def export(self, items: list[dict], fmt: str = "csv") -> str
```

## Auth — Google OAuth (auth/google.py)

`login_with_google(page, email, password)` es reutilizable por cualquier scraper que use Google login.

Flujo:
1. Hace clic en "Continue with Google" (llamador externo)
2. Detecta popup o redirect a `accounts.google.com`
3. Llena email → presiona Next
4. Llena password → presiona Next
5. Acepta pantalla de consentimiento (Continue / Accept / Allow)
6. Espera redirect de vuelta al sitio original
7. Si hay CAPTCHA/2FA, fallback a manual
