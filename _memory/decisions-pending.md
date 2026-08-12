# Decisiones pendientes

Estas decisiones están documentadas como ADR en `docs/sdlc/03-architecture/adrs/`.
Pendientes de implementación.

| Decisión | ADR | Contexto | Estado |
|----------|-----|----------|--------|
| CounterAgent con scatter-gather | ADR-001 | Buscar en N OTAs en paralelo con estrategia first/all | ✅ Implementado en `src/webscraper/agents/counter_agent.py` |
| UserContext + AuthMiddleware | ADR-002 | Inyectar rol y permisos en cada request | ✅ Implementado en `src/webscraper/shared/auth/user_context.py` + `jwt.py` |
| AuditPort + adapters | ADR-003 | Trazar cada operación (quién, cuándo, qué) | Pendiente |
| Gateway rutas /api/v1/ | ADR-004 | Unificar endpoints bajo prefijo versionado | Pendiente |
