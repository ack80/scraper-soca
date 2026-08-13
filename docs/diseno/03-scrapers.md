# WebScraper — Scrapers

Cada scraper es un **plugin autocontenido** con todo lo que necesita:

```
scrapers/<nombre>/
├── scraper.py   ← hereda de AbstractScraper
├── schema.py    ← selectores, URLs, modelos del dominio
├── api.py       ← FastAPI router (opcional, se registra automáticamente)
└── cli.py       ← CLI entry point
```

## Registro

En `scrapers/__init__.py` se importa cada scraper. Al importarse, el scraper se autoregistra y su router se expone automáticamente en la app:

```python
import webscraper.scrapers.sri.scraper      # noqa: F401
import webscraper.scrapers.sri.api          # noqa: F401
import webscraper.scrapers.cheapoair.scraper  # noqa: F401
import webscraper.scrapers.cheapoair.api      # noqa: F401
```

## Scrapers actuales

| Scraper | Autenticación | Estado |
|---------|---------------|--------|
| SRI | RUC + password | ✅ Funcional |
| CheapOair | Google OAuth (login_with_google) | ✅ Funcional |
| Flights | — | ⏳ Placeholder |

## Para agregar un scraper nuevo

1. Crear `scrapers/<nombre>/` con scraper.py, schema.py, api.py, cli.py
2. Importar en `scrapers/__init__.py`
3. El resto (API, registry) es automático
