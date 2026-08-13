# Code — Referencia

## Requisitos

- Python 3.11+
- Playwright (`uv run playwright install chromium`)
- Navegador Chrome/Chromium instalado

## Setup

```bash
uv sync
uv run playwright install chromium
cp .env.example .env  # configurar credenciales
```

## Ejecutar

### API

```bash
uv run uvicorn webscraper.main:app --reload
```

### CLI SRI

```bash
uv run python -m webscraper.scrapers.sri.cli --empresa rapivisa --ano 2026 --mes 6
uv run python -m webscraper.scrapers.sri.cli --empresa rapivisa --init
```

### CLI CheapOair

```bash
uv run python -m webscraper.scrapers.cheapoair.cli --init
uv run python -m webscraper.scrapers.cheapoair.cli --origin JFK --destination LAX --depart 2026-08-15
```

## Estructura de paquetes

```
src/webscraper/
├── main.py                     ← FastAPI app, lifespan, DB init
├── api/
│   └── management.py           ← GET /scrapers/
├── shared/
│   ├── ports.py                ← DatabasePort, BrowserPort, NotifierPort, ScraperResult
│   ├── base_scraper.py         ← AbstractScraper (ABC)
│   ├── config.py               ← pydantic-settings Settings
│   ├── models.py               ← SQLAlchemy ORM (ScraperJob, ScraperResult)
│   ├── schemas.py              ← Pydantic (SearchRequest, SearchResponse, ScraperInfo)
│   └── auth/google.py          ← login_with_google reusable
├── adapters/
│   ├── database/
│   │   ├── sqlite.py           ← SQLiteAdapter (DatabasePort)
│   │   └── supabase.py         ← SupabaseAdapter (DatabasePort)
│   ├── browser/
│   │   └── playwright.py       ← PlaywrightAdapter (BrowserPort)
│   └── notifiers/
│       └── email.py            ← EmailNotifier (NotifierPort)
└── scrapers/
    ├── __init__.py             ← Registry: register(), get(), all(), routers
    ├── sri/                    ← SRI Comprobantes Electrónicos
    ├── cheapoair/              ← CheapOair Vuelos y Hoteles
    └── flights/                ← Placeholder
```

## Convenciones

- **Scrapers**: heredan de `AbstractScraper`, se auto-registran via `register()` al importarse.
- **Routers FastAPI**: se auto-registran via `register_router()`.
- **Ports**: interfaces abstractas en `shared/ports.py`; implementaciones en `adapters/`.
- **Tests**: un archivo por módulo en `tests/webscraper/`, usando `pytest.mark.asyncio` para tests async.
- **Mocking**: los scrapers aceptan `BrowserPort | None` en constructor para inyectar mocks en tests.

## Linting y type checking

```bash
uv run ruff check src/webscraper/
uv run mypy src/webscraper/
uv run pytest tests/webscraper/
```
