# Discovery — Índice

Fase de investigación y descubrimiento. Captura el problema del usuario
y lo convierte en el PRD que alimenta los requisitos.

## Flujo de trabajo

```
01-prd-plataforma-scraping.md   ← BORRADOR (iterar aquí con el PO)
        ↓  aprobación
output/prd-v1.md                ← ARTEFACTO APROBADO v1
output/prd-v2.md                ← siguiente versión cuando haya cambios
```

## Archivos

| Archivo | Tipo | Descripción |
|---------|------|-------------|
| `01-prd-plataforma-scraping.md` | Borrador | Documento de trabajo — se itera hasta aprobación |
| `rfc-ayax-agent.md` | RFC | Propuesta: Agente AYAX con inteligencia de precios y automatización |
| `output/prd-v1.md` | Artefacto v1 | PRD aprobado — input para `02-requirements/` |

## Convención de versionado

- Borrador: un solo archivo, se edita en cada iteración
- Output: archivo por versión aprobada (`prd-v1.md`, `prd-v2.md`, ...)
- Nunca editar el output directamente — siempre editar el borrador y generar nuevo output

## Herramienta responsable

Agente PO (Kiro) — invocar con `#product-owner`
