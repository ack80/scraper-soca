# Contexto actual del proyecto

**Última actualización:** 2026-08-12

## Estado general

| Área | Estado |
|------|--------|
| Documentación SDLC | ✅ Completa (8 fases, 25 archivos) |
| SRI scraper | ✅ Funcional y verificado en producción (rapivisa + worldclass) |
| CheapOair scraper | ✅ Funcional (Google OAuth) |
| Booking scraper | ✅ Funcional (Google OAuth con type vs fill) |
| Systemsoca scraper | ✅ Migrado y probado (worldclass + discovery) |
| CounterAgent (scatter-gather) | ✅ Implementado (ADR-001) |
| UserContext + AuthMiddleware | ✅ Implementado (ADR-002) |
| Legacy worldclass_scraper | ✅ Archivado en src/legacy/ |
| Configuración Cursor | ✅ .cursor/rules, skills, mcp.json (2026-08-12) |
| Configuración _config/_manifest | ✅ Eliminados; fusionados en AGENTS.md + scripts/validate/ + docs/sdlc/ |
| AuditPort + adapters | ⏳ Pendiente |
| Gateway /api/v1/ | ⏳ Pendiente |
| Deploy | 🔮 Post-MVP |

## Estructura del repo

```
opencode.jsonc       → Config opencode (JSONC con comentarios)
AGENTS.md            → Guía del proyecto para agentes IA (auto-cargado)
.opencode/agents/    → Agentes: scraper-engineer, docs-writer, quality-revisor
.opencode/skills/    → Skills: crear-scraper, docs-sdlc, test-scraper
docs/sdlc/           → Documentación del producto por fase SDLC
_memory/             → Memoria de sesiones de IA (context.md, sessions/)
scripts/validate/    → Validación SDLC y enlaces en docs
.cursor/             → Config Cursor: rules, skills, mcp.json
docs/sdlc/           → Documentación del producto por fase SDLC
src/                 → Código fuente
  ├── webscraper/
  │   ├── agents/          → CounterAgent (scatter-gather)
  │   ├── adapters/        → Browser (Playwright), DB, Notifier adapters
  │   ├── api/             → FastAPI routers
  │   ├── scrapers/        → Scrapers individuales (sri, booking, cheapoair, systemsoca, flights)
  │   └── shared/          → config, ports, auth, base_scraper
  └── legacy/
      └── worldclass_scraper/ → Legacy (conservado, no activo)
```

## Scraper SRI — estado operativo

- **CLI**: `uv run python -m webscraper.scrapers.sri.cli --empresa <name> --ano <YYYY> --mes <M> --tipo <T>`
- **Credenciales**: `.env` por empresa (`RAPIVISA_SRI_RUC/_PASSWORD`, `WORLDCLASS_SRI_RUC/_PASSWORD`)
- **Salida**: `output/sri/<empresa>/<Tipo>/<YYYY-MM>/resultados.csv` + `sri-NN.pdf` (ruta construida en `_output_dir()`, sin hardcoding)
- **Perfiles Chrome**: `~/.webscraper-profiles/<empresa>/` (gitignored)
- Ran verificado: rapivisa 2026-06 y 2026-07 (18 PDFs), worldclass 2026-07 (50 PDFs, 81 comprobantes esperados)

### Fixes aplicados (2026-07/08)

1. **Paginación dinámica**: `_consultar()` sigue paginando mientras el botón "siguiente" esté habilitado (ya no rompe tras la primera página por un regex de `pagina_actual`), y `download()` itera página por página descargando solo las filas visibles (`_idx` en el DOM). Bug detectado cuando worldclass tenía >25 resultados.
2. **Guardrail `_output_dir()`**: retorna `None` si faltan `empresa`/`ano`/`mes` → `download()`/`export()` abortan sin crear dirs basura como `output/sri/default/Factura/sin-periodo/`.
3. **`pdf_path` en CSV**: `download()` pobla `fila["pdf_path"]` con la ruta absoluta de cada PDF.
4. **Aislamiento de tests**: fix en `tests/test_output_structure.py` (fixture que restaura `sys.modules`) — sus dummies de `playwright.async_api` rompían `test_adapters.py` en la misma sesión. 442 tests pasando.
5. **Selector Consultar**: `schema.py` usa `button[id$=":btnConsultarSinRe"]` (el DOM real del SRI).
6. **Lifecycle navegador**: `search()` conserva el contexto en `self._ctx` para que `download()` funcione; nuevo `close()`.
7. **Selector `btnConsultarSinRe`**: el button de consulta real del portal (antes se usaba `btnBuscar` que no existe en el DOM actual).

## Impresión L4260

Combinar lote con `pdfunite` + `lp -d EPSON_L4260_Series -o outputorder=reverse -o media=A4` (bandeja FaceUp → orden inverso para montón ordenado con sri-01 arriba).

## Configuración opencode (2026-08-12)

- `opencode.jsonc` en raíz (JSONC con comentarios, `$schema` incluido). Reemplaza `.opencode/config.json` (ubicación no reconocida por la doc oficial).
- Agentes migrados a archivos frontmatter en `.opencode/agents/*.md`.
- Skills reales creadas en `.opencode/skills/{crear-scraper,docs-sdlc,test-scraper}/SKILL.md`.

## Próximos pasos

1. AuditPort + adapters (ADR-003)
2. Gateway rutas /api/v1/ (ADR-004)