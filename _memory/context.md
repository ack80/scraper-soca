# Contexto actual del proyecto

**Última actualización:** 2026-07-22

## Estado general

| Área | Estado |
|------|--------|
| Documentación SDLC | ✅ Completa (8 fases, 25 archivos) |
| SRI scraper | ✅ Funcional |
| CheapOair scraper | ✅ Funcional (Google OAuth) |
| Booking scraper | ✅ Funcional (Google OAuth con type vs fill) |
| Systemsoca scraper | ✅ Migrado y probado (worldclass + discovery) |
| CounterAgent (scatter-gather) | ✅ Implementado (ADR-001) |
| UserContext + AuthMiddleware | ✅ Implementado (ADR-002) |
| Legacy worldclass_scraper | ✅ Archivado en src/legacy/ |
| AuditPort + adapters | ⏳ Pendiente |
| Gateway /api/v1/ | ⏳ Pendiente |
| Deploy | 🔮 Post-MVP |

## Estructura del repo

```
_manifest/     → Manifiesto SDLC (RFC-000)
_specs/        → Especificaciones del producto
_memory/       → Memoria de sesiones de IA (versionado)
_config/       → Herramientas: agents, MCP, harness, CI, editor
docs/sdlc/     → Documentación del producto por fase SDLC
src/           → Código fuente
  ├── webscraper/
  │   ├── agents/          → CounterAgent (scatter-gather)
  │   ├── adapters/        → Browser, DB, Notifier adapters
  │   ├── api/             → FastAPI routers
  │   ├── scrapers/        → Scrapers individuales (sri, booking, cheapoair, systemsoca)
  │   └── shared/
  │       └── auth/        → AuthPort, FormAuth, BookingAuth, JWT, UserContext
  └── legacy/
      └── worldclass_scraper/ → Legacy (conservado, no activo)
```

## Última sesión

2026-07-23 — systemsoca migrado y probado, CounterAgent + UserContext implementados

## Próximos pasos

1. AuditPort + adapters (ADR-003)
2. Gateway rutas /api/v1/ (ADR-004)
