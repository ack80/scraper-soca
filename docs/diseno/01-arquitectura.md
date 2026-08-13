# WebScraper — Arquitectura

## Estructura de carpetas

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

## Flujo de una petición

```
Gateway (FastAPI)
  └── AuthMiddleware → UserContext
       └── Agent
            └── Scraper(s) — reciben params, no saben quién es el usuario
```

## Stack

| Capa | Hoy | Mañana |
|------|-----|--------|
| Gateway | FastAPI | Kong/Traefik + FastAPI backend |
| Auth | API key / token fijo | Supabase Auth / Auth0 + JWT |
| Audit | stdout / SQLite | Supabase audit_log |
| DB | SQLite (dev) / Supabase | Supabase / PostgreSQL |
| Browser | Playwright persistent | Playwright pool |
| Scrapers | SRI + CheapOair | +Expedia, Kayak, Google Flights |
| Agents | — | Counter, Supervisor, Director |
