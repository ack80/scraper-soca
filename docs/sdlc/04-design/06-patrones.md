# Design — Patrones

## Scatter-Gather (Fan-Out)

### First (default)

Dispara N tareas en paralelo. La primera en responder gana. Cancela el resto.

```python
done, pending = await asyncio.wait(tasks.values(), return_when=FIRST_COMPLETED, timeout=45)
```

### All

Espera todas las tareas. Consolida y deduplica resultados.

```python
results = await asyncio.gather(*tasks.values(), return_exceptions=True)
consolidado = consolidate([r for r in results if isinstance(r, ScraperResult)])
```

## Sync vs Async

| Modo | Uso | Respuesta |
|------|-----|-----------|
| Sync | Cotización en línea | 200 + resultado |
| Async | Búsqueda pesada | 202 + job_id |

## Scheduled tasks

El scheduler ejecuta agents con frecuencia configurable:

```json
{
  "agent": "supervisor",
  "method": "monitorear_precios",
  "every": "6h",
  "params": { "ruta": "JFK→LAX", "tope": 500 }
}
```
