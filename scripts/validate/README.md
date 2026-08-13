# Validación del repo

Scripts de validación de estructura SDLC y enlaces en documentación.

| Script | Propósito |
|--------|-----------|
| `validate-phase.sh` | Verifica las 8 fases SDLC en `docs/sdlc/` |
| `check-references.sh` | Busca enlaces rotos entre documentos |

```bash
bash scripts/validate/validate-phase.sh
bash scripts/validate/check-references.sh
```

También corren en CI: `.github/workflows/validate.yml`.
