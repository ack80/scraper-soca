# Harness — Validación del proyecto

Scripts que verifican que la estructura del proyecto esté completa y consistente.

## Scripts

| Script | Propósito |
|--------|-----------|
| `validate-phase.sh` | Verifica que existan las 8 fases SDLC en `docs/sdlc/` |
| `check-references.sh` | Busca enlaces rotos entre documentos |

## Uso

```bash
bash _config/harness/validate-phase.sh
bash _config/harness/check-references.sh
```

Se ejecutan automáticamente en CI (ver `_config/ci/validate.yml`).
