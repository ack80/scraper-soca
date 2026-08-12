# RFC-000: Manifiesto del proyecto — SDLC + Ecosistema AI

**Fecha:** 2026-07-22

**Estado:** Aceptada

## 1. Propósito

Este archivo es el primero que lee la IA al iniciar en este proyecto.
Define el ciclo de vida, la estructura del repositorio y cómo se organiza
cada tipo de documento. Sin esto, la IA improvisa.

## 2. Ciclo SDLC (Software Development Life Cycle)

El producto se documenta siguiendo 8 fases en orden. Cada fase tiene su
carpeta en `docs/sdlc/`. No se salta una fase, no se mezclan.

```
00-vision         → el norte, principios, roles de usuario
01-prd            → qué producto, para quién, qué hace
02-requirements   → RF, RNF, reglas de negocio
03-architecture   → capas, stack, estructura de carpetas, ADRs
04-design         → interfaces, patrones, contratos, flujos
05-code           → cómo ejecutar, setup, scripts
06-deploy         → infraestructura, CI/CD, env vars
07-roadmap        → plan de ejecución, dependencias, estados
```

## 3. Estructura del repositorio

```
/
├── _manifest/     → [PRIMERO] Manifiesto del proyecto. RFC que define cómo se construye.
│   └── RFC-000-complete-sdlc.md  ← este archivo
├── _specs/        → Especificaciones del producto. RFs, RNFs, reglas de negocio.
├── _memory/       → Memoria de sesiones de la IA. Contexto, checkpoints.
├── _config/       → Herramientas de desarrollo: agents, MCP, harness, CI, editor.
├── docs/sdlc/     → Documentación del producto por fase SDLC.
└── src/           → Código fuente del producto.
```

## 4. Orden de lectura para la IA

| Orden | Carpeta                | Qué lee la IA                                          |
| ----- | ---------------------- | ------------------------------------------------------ |
| 1     | `_manifest/RFC-000.md` | Cómo se construye el proyecto, su estructura, su ciclo |
| 2     | `_specs/`              | Qué producto voy a construir (requisitos)              |
| 3     | `_memory/`             | Contexto de sesiones anteriores (si existe)            |
| 4     | `_config/`             | Cómo configurar herramientas: agents, MCP, harness     |
| 5     | `docs/sdlc/`           | Documentación del producto para consulta específica    |

## 5. Herramientas

| Herramienta    | Uso                                                               |
| -------------- | ----------------------------------------------------------------- |
| opencode       | CLI principal. Lee `opencode.json` como instrucción inicial.      |
| MCP            | Servidores para desarrollo (filesystem, git, github).             |
| Skills         | Instrucciones reutilizables para tareas recurrentes.              |
| Cursor / Cline | Alternativas. Sus reglas viven en `.cursorrules` y `.clinerules`. |

## 6. Reglas

- Cada archivo pertenece a una sola fase SDLC
- Las decisiones técnicas se registran como ADR en `docs/sdlc/03-architecture/adrs/`
- Los estándares de calidad están en `_config/harness/`
- Antes de mergear, corre el harness: `bash _config/harness/validate-phase.sh`
- `_memory/` es solo para la IA. No se versiona. Se ignora en `.gitignore`.
- `_specs/` contiene especificaciones del producto. No confundir con `docs/sdlc/`.
