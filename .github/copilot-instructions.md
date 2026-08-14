# Instrucciones Copilot específicas para este repositorio

Resumen del proyecto
- Plataforma: Python 3.14, manejada con `uv`.
- Estructura clave: `src/webscraper/`, `docs/sdlc/`, `AGENTS.md`.

Qué leer primero
- AGENTS.md (root)
- docs/sdlc/
- _memory/context.md

Preferencias y reglas para Copilot
- Modelo preferido: gpt-5-mini (o `auto`).
- Priorizar: seguridad (no exponer credenciales), pruebas, y estilo del repo.
- Formato: usar Black (line-length=100), isort, Ruff. Ejecutar `uv run ruff check src/ tests/` y `uv run pytest -q` antes de proponer cambios.

Comandos útiles (para incluir en sugerencias y PRs)
- Tests: `uv run pytest -q`
- Lint: `uv run ruff check src/ tests/`
- Typecheck: `uv run mypy src/`
- Ejecutar scrapers: `uv run webscraper-sri` (ver docs para flags)

Políticas al modificar código
- Añadir tests que cubran cambios funcionales.
- No incluir credenciales en el código; usar `.env` y perfiles en `~/.webscraper-profiles/`.
- Seguir estilo: line-length=100, double quotes.
- Cuando se hagan commits/PRs, ejecutar los comandos de arriba y documentar la verificación en la descripción del PR.
- No añadir automáticamente "Co-authored-by: Copilot" a commits. Reglas aplicadas:
  - Local: instalar el hook Git `.githooks/prepare-commit-msg` y configurar `git config core.hooksPath .githooks` para eliminar líneas "Co-authored-by:.*Copilot" en los mensajes de commit.
  - CI: el workflow `.github/workflows/check-coauthor.yml` falla si algún commit en el PR contiene "Co-authored-by: Copilot".
  - Si se necesita preservar la coautoría para un caso especial, exportar `KEEP_COPILOT_COAUTHOR=1` localmente antes de commitear para omitir el hook.
  - Corrección: para quitar la línea de commits ya enviados, rehacer el mensaje del commit y forzar push (usar con cuidado):
    git commit --amend -m "$(git log -1 --pretty=%B | sed '/^Co-authored-by:/d')" && git push --force <remote> <branch>


Agentes y configuración relacionada
- Copilot lee: `AGENTS.md`, `.github/copilot-instructions.md`, `.opencode/` y `.cursor/` (si existen).
- Mantener `AGENTS.md` actualizado con los roles y flujos de los agentes.
- Para tareas automáticas usar agents tipo `task` o `general-purpose` y definir pasos en `.opencode/copilot-setup-steps.yml` si aplica.

Archivos y carpetas sensibles (no modificar)
- `.env`, `.webscraper-profiles/`, `output/` (gitignored).

Cómo pedir cambios a Copilot
- Ser explícito: indicar el objetivo, comandos de verificación, tests a ejecutar y límites (no tocar legacy/legacy/).
- Ejemplo: "Refactorizar scraper SRI para usar nuevo puerto de autenticación; ejecutar `uv run pytest tests/webscraper/ -q` y `uv run ruff check src/webscraper/scrapers/sri/` antes de generar PR."

Contacto y contexto adicional
- Revisar `docs/sdlc/` para políticas de SDLC y `docs/sdlc/03-architecture/adrs/` para decisiones arquitectónicas.

---
Generado automáticamente: plantillas de instrucciones Copilot para ayudar a producir cambios seguros y verificables. Ajusta según prefieras.