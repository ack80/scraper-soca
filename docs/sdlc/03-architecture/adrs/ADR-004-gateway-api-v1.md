# ADR-004: Gateway con prefijo /api/v1/

**Estado:** Pendiente de implementación  
**Fecha:** 2026-07-22  
**Decisores:** @rujanad  

## Contexto
Actualmente los scraper routers se montan directamente en la app FastAPI (`/sri`, `/cheapoair`). Sin versionado, cambiar un endpoint rompe clientes existentes.

## Decisión
- Gateway router que monta todos los sub-routers bajo `/api/v1/`.
- La app raíz redirige `/` a `/api/v1/docs` para Swagger.
- Los routers internos siguen usando sus prefijos originales; el gateway los anida.
- Ejemplo: `/api/v1/sri/search`, `/api/v1/scrapers/`.

## Consecuencias
- Positivas: versionado claro; coexistencia de v1 y v2 futura; Swagger en `/api/v1/docs`.
- Negativas: redirección adicional (mínimo overhead); requiere migrar URLs en clientes existentes.
