---
name: docs-sdlc
description: Escribe o actualiza documentación del producto por fases SDLC en docs/sdlc/. Usar cuando se pida documentar, escribir specs, ADRs o actualizar docs del proyecto.
---

# Documentación SDLC

## Estructura por fase

Cada archivo de `docs/sdlc/` pertenece a una sola fase:

```
00-vision, 01-discovery, 02-requirements, 03-architecture,
04-design, 05-implementation, 06-deploy, 07-roadmap
```

No mezclar vision con design, ni design con specs, ni specs con code.

## ADRs

Las decisiones técnicas se registran como `ADR-NNN-<titulo>.md` en `docs/sdlc/03-architecture/adrs/`.
Un ADR incluye: Contexto → Decisión → Alternativas → Consecuencias.

## Reglas

- Mantener índice actualizado (`docs/sdlc/README.md` o el índice del repo).
- Registrar decisiones nuevas en `_memory/decisions-pending.md` antes de escribir el ADR.
- Lenguaje: español (consistente con el resto de la doc del proyecto).
- Después de cambios grandes, actualizar `_memory/context.md` y `CHANGELOG.md`.
