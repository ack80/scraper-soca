# WebScraper — API Gateway

Único punto de entrada. Resuelve auth → audit → routing → agent.

## Pipeline

```
Request → AuthMiddleware → UserContext → AuditMiddleware → RateLimit → Router → Agent → Response
```

## Endpoints

```
POST /api/v1/counter/cotizar     → CounterAgent.cotizar_vuelo()
POST /api/v1/counter/facturar    → CounterAgent.facturar_cliente()
GET  /api/v1/supervisor/reporte  → SupervisorAgent.reporte_diario()
GET  /api/v1/admin/scrapers      → Lista scrapers registrados
```

## UserContext

Inyectado por middleware en cada request:

```python
@dataclass
class UserContext:
    user_id: str
    role: str              # counter | supervisor | director | admin
    tenant: str            # empresa/cliente
    permissions: list[str] # granular: "flights:search", "sri:facturar"
```

Hoy: API key fija. Mañana: JWT contra Supabase Auth / Auth0.

## Auditoría

```python
class AuditPort(ABC):
    async def log(self, user: UserContext, action: str, resource: str, result: Any)

# Adapter concreto:
class SupabaseAudit(AuditPort): ...   # tabla audit_log
class SQLiteAudit(AuditPort): ...     # archivo local
```

Toda operación queda trazada: quién, cuándo, qué, resultado.
