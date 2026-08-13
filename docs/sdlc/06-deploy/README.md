# Deploy — Infraestructura

## Estado actual

Ejecución local en servidor Linux sin contenedores.

## Variables de entorno

| Variable | Obligatoria | Descripción |
|----------|-------------|-------------|
| `CHEAPOAIR_EMAIL` | Sí | Email cuenta Google para CheapOair |
| `CHEAPOAIR_PASSWORD` | Sí | Contraseña cuenta Google |
| `BOOKING_EMAIL` | No | Email Booking.com para login personalizado |
| `BOOKING_PASSWORD` | No | Contraseña Booking.com |
| `SRI_RUC` | Según scraper | RUC para SRI |
| `SRI_PASSWORD` | Según scraper | Contraseña SRI |
| `{EMPRESA}_SRI_RUC` | Según scraper | RUC multi-empresa (ej: RAPIVISA_SRI_RUC) |
| `{EMPRESA}_SRI_PASSWORD` | Según scraper | Contraseña multi-empresa |
| `WS_DB_TYPE` | No | sqlite (default) o supabase |
| `WS_SUPABASE_URL` | Según DB | URL de Supabase |
| `WS_SUPABASE_KEY` | Según DB | Key de Supabase |
| `WS_PROFILE_DIR` | No | Directorio de perfiles Chrome (default: ~/.webscraper-profiles) |

## Seguridad

- Credenciales solo en `.env`, nunca en código
- Perfiles de Chrome persistentes en disco local
- Auditoría local vía SQLite (futuro: Supabase)

## CI/CD (GitHub Actions)

Workflow en `.github/workflows/validate.yml`:
1. `ruff` lint + format check
2. `mypy` type check estricto
3. `pytest` en `tests/webscraper/`
4. Validación de fases SDLC (chequeo de referencias entre docs)

Requiere: `uv sync --dev`

### Para activar CI

```bash
git remote add origin <url>
git push origin main
```

## Docker (futuro)

```dockerfile
# Ejemplo de Dockerfile para producción
FROM python:3.11-slim
RUN pip install uv
RUN uv sync
RUN uv run playwright install chromium
CMD ["uv", "run", "uvicorn", "webscraper.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Roadmap de deploy

- [ ] Docker container por agente
- [ ] Docker Compose para stack completo (API + scrapers + DB)
- [ ] CI/CD automatizado con GitHub Actions
- [ ] Health check endpoint (`GET /health`)
- [ ] Gateway versionado (`/api/v1/`)
