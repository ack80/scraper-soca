---
name: test-scraper
description: Prueba y verifica scrapers con Playwright y pytest. Usar cuando se pida probar un scraper, correr tests de un scraper, o depurar selectores/login contra sitios reales.
---

# Probar scrapers

## Verificación enfocada

Tras cambios en un scraper:

```bash
uv run pytest tests/webscraper/ -q
uv run ruff check src/webscraper/scrapers/<scraper>/
```

Suite completa: `uv run pytest -q` (debe quedar todo verde).
Typecheck: `uv run mypy src/`.

## Pruebas contra el sitio real (producción)

- **SRI**: usar el CLI. Los parámetros vienen del usuario o `.env` (`SRI_ANO`, `SRI_MES`, `SRI_TIPO`). No correr contra el SRI real sin pedir confirmación al usuario.
  ```bash
  uv run python -m webscraper.scrapers.sri.cli --empresa <name> --ano 2026 --mes 7 --tipo 1
  ```
- reCAPTCHA: el scraper reintenta hasta 20 veces; si falla avisa "✗ No se pudo superar el reCAPTCHA".
- Login: perfiles autenticados en `~/.webscraper-profiles/<empresa>/`; usar `--init` si la sesión expiró.

## Gotchas conocidos

- La tabla del SRI pagina (25 ó 50 filas): no asumir una sola página; `_consultar()`/`download()` ya paganinan dinámicamente.
- Los tests pueden contaminar `sys.modules` (fix en `tests/test_output_structure.py`); no romper el aislamiento entre tests — correr la suite completa al final.
- `pytest-asyncio` usa strict mode: marcar tests async con `@pytest.mark.asyncio`.
