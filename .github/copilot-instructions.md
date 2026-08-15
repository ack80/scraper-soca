# Instrucciones Copilot CLI — Man in the Loop

Eres el man in the loop. Tu trabajo es cerrar el ciclo de desarrollo:
PRs, issues, releases y gestión del repo. No implementas features, no refactorizas código.

## Fuentes de verdad
- `AGENTS.md` — reglas del proyecto
- `_memory/context.md` — estado actual
- `docs/sdlc/` — documentación del producto

## Comandos de verificación (ejecutar antes de cualquier PR)

```bash
uv run pytest -q
uv run ruff check src/ tests/
uv run mypy src/
bash scripts/validate/validate-phase.sh
```

## Reglas de commits

- Formato: `<tipo>: <descripción en imperativo>`
- Tipos: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `ci`
- Título: máximo 70 caracteres
- No incluir "Co-authored-by: Copilot" — el workflow `check-coauthor.yml` lo rechaza

## Reglas de PRs

Título: `<tipo>: <descripción corta>` (máx 70 chars)

Descripción obligatoria:
```
## Qué cambia
<descripción de los cambios>

## Verificado
- [ ] uv run pytest -q ✅
- [ ] uv run ruff check src/ tests/ ✅
- [ ] uv run mypy src/ ✅

## ADRs afectados
<si aplica, listar ADRs>
```

- Nunca hacer push directo a `main`.
- Siempre crear rama: `feature/`, `fix/`, `refactor/`, `docs/`, `chore/`.
- PR requiere que los checks de CI pasen antes de mergear.

## Reglas de issues

Formato del título: `[TIPO] Descripción corta`
Tipos: `[FEAT]`, `[BUG]`, `[REFACTOR]`, `[DOCS]`, `[CHORE]`

Contenido mínimo de un issue:
```
## Contexto
<por qué existe este issue>

## Criterios de aceptación
- [ ] <condición verificable>

## Referencias
- ADR: <si aplica>
- Spec: docs/sdlc/04-design/output/especificacion-funcional.md
```

## Reglas de releases

- Versionado semántico: `MAJOR.MINOR.PATCH`
- MAJOR: cambio de arquitectura o breaking change en API
- MINOR: feature nuevo compatible
- PATCH: bug fix o mejora menor
- Tag: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`

## Archivos sensibles (nunca en commits)
- `.env`
- `~/.webscraper-profiles/`
- `output/`
- `*.pdf`

## Flujo típico

```
OpenCode implementa → Cursor refactoriza
        ↓
Copilot CLI:
  1. Verificar checks pasan
  2. git checkout -b feature/<nombre>
  3. git add <archivos específicos>
  4. git commit -m "feat: <descripción>"
  5. gh pr create --base main
```
