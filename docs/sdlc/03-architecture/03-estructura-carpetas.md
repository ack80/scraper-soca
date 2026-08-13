# Estructura de carpetas

```
src/webscraper/
├── main.py                       ← FastAPI app (gateway ligero)
├── shared/                       ← infraestructura genérica
│   ├── ports.py                  ← DatabasePort, BrowserPort, NotifierPort
│   ├── base_scraper.py           ← AbstractScraper
│   ├── config.py                 ← pydantic-settings
│   ├── models.py                 ← SQLAlchemy ORM
│   ├── schemas.py                ← Pydantic: SearchRequest, ScraperInfo
│   └── auth/
│       └── google.py             ← login_with_google() reutilizable
├── adapters/                     ← implementaciones concretas
│   ├── database/{sqlite,supabase}.py
│   ├── browser/playwright.py
│   └── notifiers/email.py
├── scrapers/                     ← feature-first, cada uno autocontenido
│   ├── sri/
│   │   ├── scraper.py, schema.py, api.py, cli.py
│   ├── cheapoair/
│   │   ├── scraper.py, schema.py, api.py, cli.py
│   └── flights/ (placeholder)
└── api/management.py             ← GET /scrapers/ (registro)
```
