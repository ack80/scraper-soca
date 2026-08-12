# Agentes — Configuración del ecosistema de desarrollo

Este archivo define los agentes especializados para el proyecto.
Cada herramienta (opencode, Cursor, Cline) lee su formato correspondiente.

## Mapa de archivos

| Herramienta | Archivo de reglas | Propósito |
|-------------|-------------------|-----------|
| opencode | `AGENTS.md` (este archivo) | Definición de sub-agentes y skills |
| Cursor | `.cursorrules` | Reglas de comportamiento para Cursor |
| Cline | `.clinerules` | Reglas de comportamiento para Cline |

## Agentes (opencode)

### scraper-engineer

Especialista en Playwright, scraping, OAuth, selectores CSS/XPath.

```json
{
  "name": "scraper-engineer",
  "description": "Construye y mantiene scrapers siguiendo la arquitectura feature-first",
  "instructions": "Cada scraper debe tener scraper.py, schema.py, api.py, cli.py dentro de scrapers/<nombre>/. Usa AbstractScraper. Registra en scrapers/__init__.py."
}
```

### docs-writer

Mantiene la documentación SDLC del producto.

```json
{
  "name": "docs-writer",
  "description": "Escribe y actualiza documentación en docs/sdlc/",
  "instructions": "Cada archivo pertenece a una sola fase SDLC. No mezclar vision con design ni design con specs."
}
```

### quality-revisor

Revisa calidad del código: tipos, linting, estructura.

```json
{
  "name": "quality-revisor",
  "description": "Valida que el código cumpla estándares definidos en _engine/quality/",
  "instructions": "Correr harness antes de aprobar. Verificar que ADRs existan para decisiones técnicas."
}
```

## Skills disponibles

| Skill | Descripción |
|-------|-------------|
| `crear-scraper` | Scaffolding de `scrapers/<nombre>/` con plantillas |
| `docs-sdlc` | Instrucciones para escribir documentación SDLC |
| `test-scraper` | Cómo probar scrapers con Playwright |
