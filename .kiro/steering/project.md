# Web Scraper Platform — Contexto para Kiro

Plataforma de scraping (Python 3.14, `uv`) con scrapers para SRI, CheapOair, Booking, Systemsoca y agentes IA. El scraper legacy de worldclass fue migrado a la nueva arquitectura.

## Fuentes de verdad

| Recurso | Ubicación |
|---------|-----------|
| Guía completa del proyecto | `AGENTS.md` |
| Contexto de sesiones IA | `_memory/context.md` |
| Documentación SDLC | `docs/sdlc/` (8 fases: `00-vision` … `07-roadmap`) |
| Config OpenCode | `opencode.jsonc`, `.opencode/` |
| Config Cursor | `.cursor/rules/`, `.cursor/skills/`, `.cursor/mcp.json` |

**Leer siempre en este orden**: `AGENTS.md` → `_memory/context.md` → `docs/sdlc/` según la tarea.

## Comandos esenciales

```bash
uv run pytest -q                          # tests
uv run ruff check src/ tests/            # lint
uv run mypy src/                         # typecheck
uv run python -m webscraper.scrapers.sri.cli   # CLI SRI
uv run python main.py                    # API FastAPI
```

Tras cambios en un scraper específico:
```bash
uv run pytest tests/webscraper/ -q
uv run ruff check src/webscraper/scrapers/<scraper>/
```

## Arquitectura

```
src/webscraper/
  scrapers/<nombre>/  → feature-first: scraper.py, schema.py, api.py, cli.py
  shared/             → config (pydantic-settings), ports, auth, base_scraper
  adapters/           → browser (Playwright), database, notifiers
  agents/             → CounterAgent (scatter-gather)
  api/                → routers FastAPI
src/legacy/
  worldclass_scraper/ → archivado, no activo
tests/webscraper/
scripts/validate/     → validación SDLC
docs/sdlc/
_memory/
```

## Reglas críticas

- No eliminar archivos sin orden explícita del usuario.
- No modificar código sin leer el contexto completo del módulo.
- Preguntar antes de ejecutar contra SRI real (producción) o imprimir.
- No lanzar scrapers por iniciativa propia.
- Mantener estilo: ruff, `line-length=100`, `quote-style=double`.
- No agregar comentarios al código salvo que sean necesarios.
- Actualizar `_memory/context.md` y `CHANGELOG.md` tras cambios relevantes.
- Los tests pueden contaminar `sys.modules` — no romper el aislamiento entre tests.
- Credenciales en `.env` por empresa (`EMPRESA_SRI_RUC`, `EMPRESA_SRI_PASSWORD`). Nunca en código.

## Scrapers activos

| Scraper | Estado | CLI |
|---------|--------|-----|
| SRI | ✅ Producción | `uv run webscraper-sri --empresa <name> --ano <YYYY> --mes <M> --tipo <T>` |
| CheapOair | ✅ Funcional | Google OAuth |
| Booking | ✅ Funcional | Google OAuth |
| Systemsoca (worldclass/discovery) | ✅ Migrado | `uv run python main.py --mode worldclass` |

## Añadir un scraper nuevo

1. Crear `src/webscraper/scrapers/<nombre>/` con `scraper.py`, `schema.py`, `api.py`, `cli.py`
2. Heredar de `AbstractScraper` (`shared/base_scraper.py`)
3. Registrar en `scrapers/__init__.py`
4. Para Systemsoca: crear `src/worldclass_scraper/schemas/<nombre>.py` y registrar en `schemas/__init__.py`

## Estado actual (2026-08-12)

- 442 tests pasando
- AuditPort + adapters: pendiente
- Gateway /api/v1/: pendiente
