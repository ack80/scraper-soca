# WebScraper — Scheduler + Workers

El scheduler y los workers son **formas de invocar agents**. No son una capa separada.

```
Gateway
  ├── sync → Agent responde directo (cotizar)
  └── async → Scheduler / Worker
       └── Queue → Worker → Agent → publica resultado
```

## Scheduler

Ejecuta agents de forma recurrente:

```python
class SupervisorAgent:
    @scheduled(every="6h")
    async def monitorear_precios(self, ctx, ruta: str, tope: float):
        resultado = await counter.buscar_vuelo({"origen": ..., "destino": ...})
        if resultado.mejor_precio < tope:
            await notifier.send(...)
```

## Worker (cola)

Para tareas async donde el usuario no espera la respuesta:

```
POST /api/v1/counter/buscar-async
  → gateway guarda en cola (Redis / SQLite / SQS)
  → responde 202 Accepted + job_id
  → worker desencola, ejecuta Agent, guarda resultado
  → el usuario consulta GET /jobs/:id
```

## Relación con agents

| Patrón | Quién invoca | El agent sabe? | Uso típico |
|--------|-------------|----------------|------------|
| Sync | Gateway HTTP | No | Cotización en línea |
| Scheduled | Scheduler | No | Monitoreo de precios |
| Async | Worker (cola) | No | Búsqueda pesada, notificaciones |
