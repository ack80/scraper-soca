# Changelog

## [Unreleased]

### Added
- scripts/validate/: Validación SDLC y enlaces en documentación
- .cursor/: Configuración Cursor (rules, skills, mcp.json)
- _manifest/: Manifiesto del proyecto con RFC-000 (SDLC + ecosistema AI)
- _specs/: Especificaciones del producto (scrapers SRI, CheapOair)
- _memory/: Directorio para memoria de sesiones de IA
- _config/: Herramientas de desarrollo (agents, MCP, harness, CI, editor)
- .opencode/config.json: Configuración de opencode con instructions al manifiesto
- docs/sdlc/: Documentación del producto por fases SDLC (25 archivos, 8 fases)
- src/webscraper/: Nueva plataforma de scraping desacoplada
  - shared/ports.py (DatabasePort, BrowserPort, NotifierPort)
  - shared/base_scraper.py (AbstractScraper)
  - shared/auth/google.py (login_with_google reutilizable)
  - scrapers/sri/ (SRI Comprobantes Electrónicos)
  - scrapers/cheapoair/ (CheapOair con Google OAuth)
  - adapters/database/ (SQLite, Supabase)
  - adapters/browser/playwright.py
  - adapters/notifiers/email.py
  - api/management.py (GET /scrapers/)
  - FastAPI app con auto-descubrimiento de routers
  - CLI para SRI y CheapOair

### Removed
- _config/: Fusionado en AGENTS.md (reglas) y scripts/validate/ (validación)
- _manifest/: Fusionado en AGENTS.md (SDLC) y docs/sdlc/
- _specs/: Fusionado en docs/sdlc/ (requisitos y PRD)

### Changed
- README.md actualizado con referencia al nuevo ecosistema de documentación
- .gitignore: ignorar _memory/, perfiles Chrome, editors

## [0.1.0] - 2026-07-15

### Added
- worldclass_scraper legacy: extracción de contratos World Class y Discovery
- Exportación a CSV y Excel
- 257 tests unitarios
