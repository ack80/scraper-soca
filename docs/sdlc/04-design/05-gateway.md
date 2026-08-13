# Design — Gateway

## Middleware pipeline

```
Request → AuthMiddleware → UserContext → AuditMiddleware → RateLimit → Router → Agent → Response
```

## UserContext

```python
@dataclass
class UserContext:
    user_id: str
    role: str              # counter | supervisor | director | admin
    tenant: str
    permissions: list[str]
```

## Auditoría

```python
class AuditPort(ABC):
    async def log(self, user: UserContext, action: str, resource: str, result: Any)
```

Implementaciones:

| Adapter | Destino |
|---------|---------|
| `SQLiteAudit` | Tabla local audit_log |
| `SupabaseAudit` | Tabla remota audit_log |

## Endpoints

| Método | Ruta | Agent | Descripción |
|--------|------|-------|-------------|
| POST | /api/v1/counter/cotizar | Counter | Buscar vuelo en N OTAs |
| POST | /api/v1/counter/facturar | Counter | Emitir comprobante SRI |
| GET | /api/v1/supervisor/reporte | Supervisor | Reporte diario |
| GET | /api/v1/admin/scrapers | Admin | Listar scrapers registrados |
