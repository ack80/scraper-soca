# ADR-003: AuditPort + Adapters

**Estado:** Pendiente de implementación  
**Fecha:** 2026-07-22  
**Decisores:** @rujanad  

## Contexto
Cada operación (búsqueda, autenticación, descarga) debe quedar trazada: quién, cuándo, qué scraper, resultado. Sin auditoría es imposible depurar fallos o medir uso.

## Decisión
- **AuditPort**: interface con `async def log(entry: AuditEntry) -> None`.
- **AuditEntry**: dataclass con `timestamp`, `user_id`, `action`, `scraper`, `params`, `status`, `duration_ms`.
- **Adapters**: dos implementaciones iniciales:
  - `SQLLiteAuditAdapter`: persiste en tabla `audit_log` de la DB local.
  - `ConsoleAuditAdapter`: imprime en stdout para desarrollo.
- Se inyecta como dependencia en los endpoints y scrapers.

## Consecuencias
- Positivas: trazabilidad completa; fácil agregar adapters (CloudWatch, DataDog).
- Negativas: overhead de escritura en cada request (mitigable con buffer asíncrono o cola en memoria).
