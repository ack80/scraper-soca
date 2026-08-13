# Web Scraper — Guía del proyecto para agentes IA

Plataforma de scraping (Python 3.14, gestionado con `uv`) con scrapers para SRI, CheapOair, Booking, Systemsoca y agentes de IA.

## Documentación y SDLC

Documentación del producto en `docs/sdlc/` — 8 fases en orden (`00-vision` … `07-roadmap`). Cada archivo pertenece a una sola fase; no mezclar. ADRs en `docs/sdlc/03-architecture/adrs/`.

| Recurso | Ubicación |
|---------|-----------|
| Docs SDLC | `docs/sdlc/` |
| Requisitos detallados | `docs/sdlc/02-requirements/` |
| Contexto de sesión IA | `_memory/context.md` |
| Config OpenCode | `opencode.jsonc`, `.opencode/` |
| Config Cursor | `.cursor/rules/`, `.cursor/skills/`, `.cursor/mcp.json` |

Orden sugerido para agentes: este archivo → `_memory/context.md` → `docs/sdlc/` según la tarea.

## Comandos esenciales

Todos los comandos usan `uv run` (no hay `npm`/`pip` directo):

| Tarea | Comando |
|---|---|
| Tests | `uv run pytest -q` |
| Lint | `uv run ruff check src/ tests/` |
| Typecheck | `uv run mypy src/` |
| CLI SRI | `uv run python -m webscraper.scrapers.sri.cli` (o `uv run webscraper-sri`) |
| API | `uv run python main.py` (FastAPI/uvicorn) |

Verificación enfocada tras cambios en scrapers: `uv run pytest tests/webscraper/ -q` y `uv run ruff check src/webscraper/scrapers/<scraper>/`.

Validación de estructura SDLC y docs:

```bash
bash scripts/validate/validate-phase.sh
bash scripts/validate/check-references.sh
```

## Arquitectura

```
src/webscraper/
  ├── scrapers/<nombre>/   → feature-first: cada scraper autocontenido
  │     ├── scraper.py     → hereda de AbstractScraper (shared/base_scraper.py)
  │     ├── schema.py      → selectores, rutas y labels
  │     ├── api.py         → router FastAPI
  │     └── cli.py         → CLI (python -m ...<scraper>.cli)
  ├── shared/              → config (pydantic-settings), ports, auth, base_scraper
  ├── adapters/            → browser (Playwright), database, notifiers
  ├── agents/              → CounterAgent (scatter-gather)
  ├── api/                 → routers FastAPI
  └── legacy/              → worldclass_scraper (archivado, no activo)
tests/webscraper/          → tests de los módulos actuales
scripts/validate/          → validación SDLC y enlaces en docs
docs/sdlc/                 → documentación del producto por fase
_memory/                   → contexto y memoria de sesiones de IA
.cursor/                   → config Cursor
.opencode/                 → config OpenCode
output/                    → salidas de los scrapers (gitignored)
```

Registrar cada scraper nuevo en `scrapers/__init__.py`. No mezclar lógica de negocio en scrapers — usar puertos de `shared/`.

## Workflow SRI (producción — cuidado)

Credenciales en `.env` por empresa: `EMPRESA_SRI_RUC` y `EMPRESA_SRI_PASSWORD`
(ej. `RAPIVISA_SRI_RUC`, `WORLDCLASS_SRI_RUC`). NO escribir credenciales en código ni en commit.

```
uv run python -m webscraper.scrapers.sri.cli --empresa rapivisa --ano 2026 --mes 7 --tipo 1
```

- Parámetros `--ano/--mes/--dia/--tipo/--output` provienen del CLI o de `.env` (`SRI_*`); faltantes → error claro con `sys.exit(1)`. Nada hardcodeado.
- Tipos (`--tipo`): 1=Factura, 6=Retencion (ver `TIPOS_COMPROBANTE` en `schema.py`).
- **Salida**: `output/sri/<empresa>/<TipoDocumento>/<YYYY-MM>/resultados.csv` + `sri-NN.pdf`. La ruta sale de `_output_dir()` en `scraper.py`, que retorna `None` (aborta sin crear nada) si faltan empresa/ano/mes.
- Perfiles Chrome autenticados en `~/.webscraper-profiles/<empresa>/` (gitignored); `.gitignore` ignora `.webscraper-profiles/`.
- El scraper navega páginas y descarga PDFs dinámicamente (la tabla del SRI pagina con 25 ó 50 filas; no asumir una sola página).
- reCAPTCHA: reintenta hasta 20 veces automáticamente; si falla avisa "✗ No se pudo superar el reCAPTCHA".
- Google OAuth: CheapOair/Booking usan `shared/auth/google.py` + `google_oauth.py`.

## Impresión de PDFs (L4260)

Para imprimir un lote de PDFs del SRI en orden correcto (montón ordenado con sri-01 arriba):

```bash
cd output/sri/<empresa>/<Tipo>/<YYYY-MM>/
pdfunite $(ls sri-*.pdf | sort) /tmp/opencode/combinado.pdf
lp -d EPSON_L4260_Series -o outputorder=reverse -o media=A4 /tmp/opencode/combinado.pdf
```

`pdfunite` y `pdftk` están disponibles. La bandeja es FaceUp, por eso se usa `outputorder=reverse`.

## Reglas de comportamiento

- No eliminar archivos a menos que el usuario lo ordene explícitamente.
- No modificar código sin entender el contexto completo.
- Preguntar antes de cambios que afecten la estructura del proyecto.
- Preguntar antes de ejecutar contra el SRI real (producción) o de imprimir — no lanzar scrapers/impresiones por iniciativa propia.
- Los tests pueden contaminar `sys.modules` (ver fix en `tests/test_output_structure.py`); no romper el aislamiento entre tests.
- Preferir editar archivos existentes; mantener estilo existente (ruff, `line-length=100`, `quote-style=double`).
- No agregar comentarios al código salvo que sea necesario.
- Resúmenes/decisiones relevantes: actualizar `_memory/context.md` y `CHANGELOG.md` cuando corresponda.