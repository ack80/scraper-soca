# Contexto del proyecto para Kiro

## Fuentes de verdad — leer en este orden

| Fuente | Qué contiene | Para qué |
|--------|-------------|----------|
| `AGENTS.md` | Reglas de comportamiento, comandos, restricciones | Cómo trabajar en este repo |
| `_memory/context.md` | Estado actual del proyecto, decisiones tomadas, qué sigue | Dónde estamos hoy |
| `docs/sdlc/` | Documentación del producto por fase | Qué estamos construyendo y por qué |

**`docs/sdlc/` es la única fuente de verdad del ciclo de desarrollo.**
Todo artefacto de producto vive ahí. Las configs de herramientas son desechables; la documentación del producto no.

## Estructura de docs/sdlc/

| Fase | Carpeta | Responsable |
|------|---------|-------------|
| Visión | `00-vision/` | Agente PO (Kiro) |
| Discovery (PRD) | `01-discovery/` | Agente PO (Kiro) |
| Requisitos FR/NFR | `02-requirements/` | Agente PO (Kiro) |
| Arquitectura / ADRs | `03-architecture/` | OpenCode (arquitecto) |
| Diseño funcional | `04-design/` | Agente BA (Kiro) |
| Implementación | `05-implementation/` | OpenCode (coder) |
| Deploy | `06-deploy/` | Copilot CLI / OpenCode (devops) |
| Roadmap | `07-roadmap/` | Agente PO (Kiro) |

## Rol de Kiro en el flujo

Kiro es **Product Owner y Business Analyst**.
No escribe código. Genera artefactos en `docs/sdlc/` para que las otras herramientas los consuman.

```
Kiro genera artefacto → docs/sdlc/<fase>/<feature>.md
        ↓
Usuario revisa y aprueba
        ↓
¿Aprobado? → pasa a la herramienta siguiente
¿No?       → itera con Kiro
```

El usuario es el quality gate. Nada pasa sin su aprobación.

## Agentes disponibles en Kiro

| Agente | Cómo invocar | Produce en |
|--------|-------------|------------|
| Product Owner | `#product-owner` o "actúa como PO" | `00-vision/`, `02-requirements/`, `07-roadmap/` |
| Business Analyst | `#business-analyst` o "actúa como BA" | `04-design/`, `05-testing/` |

## Flujo completo de herramientas

```
Kiro (PO/BA)     → docs/sdlc/02-requirements/ y 04-design/
        ↓ usuario aprueba
OpenCode         → src/ (implementa desde 04-design/)
        ↓ usuario aprueba
Cursor           → src/ (refactoriza, deuda técnica)
        ↓ usuario aprueba
Copilot CLI      → git, PRs, issues, repo
```

Cada herramienta lee `AGENTS.md` y `_memory/context.md` como base.
Cada herramienta lee la fase de `docs/sdlc/` que le corresponde.
Ninguna herramienta duplica contexto — todas apuntan a las mismas fuentes.
