---
name: crear-scraper
description: Realiza el scaffolding de un scraper nuevo en scrapers/<nombre>/ siguiendo la arquitectura feature-first. Usar si el usuario pide "crear un scraper", "scaffold", "nuevo scraper" o menciona un sitio/portal nuevo a scrapear.
---

# Crear un scraper nuevo

## Estructura obligatoria

Cada scraper vive en `src/webscraper/scrapers/<nombre>/` con estos archivos:

```
scrapers/<nombre>/
  ├── __init__.py     → opcional (puede re-exportar)
  ├── scraper.py     → hereda de AbstractScraper (shared/base_scraper.py)
  ├── schema.py      → selectores, rutas, labels y output_base
  ├── api.py         → router FastAPI (prefix o registrable)
  └── cli.py         → CLI con python -m webscraper.scrapers.<nombre>.cli
```

## Pasos

1. Crear `schema.py` con el `BaseContractSchema` (o esquema base usado por el resto): selectores CSS/XPath, URLs, labels y `output_base`.
2. Crear `scraper.py` con una clase que herede de `AbstractScraper`:
   - Definir `name`, `label`, `version`.
   - Inyectar dependencias por puertos de `shared/ports.py` (auth, browser, db, notifier).
   - Implementar `validate()`, `search(params)`, `download(items)`, `export(items)`, `close()`.
   - Registrar la instancia con `register(SriScraper())` al final (ver `scrapers/sri/scraper.py`).
3. Crear `api.py`: router FastAPI que use `get("<nombre>")` del registro (`scrapers/__init__.py`) y `register_router`.
4. Crear `cli.py`: argparse con `build_parser()`, `async main()`, `sync_main()`; resolver config vía `shared/config.py` y `.env`.
5. Registrar en `src/webscraper/scrapers/__init__.py`.
6. Añadir tests en `tests/webscraper/test_<nombre>_*.py` y actualizar `_memory/context.md`.

## Reglas

- No mezclar lógica de negocio en el scraper — usar puertos de `shared/`.
- No hardcodear credenciales: van en `.env` (`<EMPRESA>_<KEY>`) o config.
- Parámetros de búsqueda siempre vienen del usuario/CLI/config, nunca fijos en código.
- Seguir estilo existente: ruff `line-length=100`, `quote-style=double`, sin comentarios innecesarios.
- Verificación: `uv run ruff check src/webscraper/scrapers/<nombre>/` y `uv run pytest tests/webscraper/ -q`.
