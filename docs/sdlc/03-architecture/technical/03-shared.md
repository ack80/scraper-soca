# Design — Shared

## Puertos (ports.py)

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

## Auth Google (auth/google.py)

`login_with_google(page, email, password)`:

1. Espera a que se abra popup o redirect a accounts.google.com
2. Llena email → Next
3. Llena password → Next
4. Acepta pantalla de consentimiento (Continue / Allow)
5. Si CAPTCHA/2FA → fallback manual
6. Espera redirect de vuelta al sitio original
