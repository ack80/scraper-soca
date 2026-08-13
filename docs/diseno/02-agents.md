# WebScraper — Agents

Los agents son la **unidad de negocio**. Orquestan scrapers y lógica. El gateway habla con agents, no con scrapers.

## Roles

| Rol | Responsabilidad |
|-----|----------------|
| **Counter Agent** | Cotizar vuelos, facturar servicios (SRI), buscar en N OTAs |
| **Supervisor Agent** | Reportes diarios, monitoreo de precios, comisiones por vendedor |
| **Director Agent** | Analytics, tendencias de temporada, márgenes por ruta |

## Counter Agent (ejemplo)

```python
class CounterAgent:
    async def cotizar_vuelo(self, ctx: UserContext, params: dict) -> Cotizacion:
        vuelos = await cheapoair.search(params)
        impuestos = await sri.consultar_tarifa(ctx.tenant)
        return Cotizacion(vuelos=vuelos, total=calcular(vuelos, impuestos))

    async def facturar(self, ctx: UserContext, cliente_id: str, comprobantes: list):
        return await sri.emitir(ctx.tenant, cliente_id, comprobantes)
```

## Supervisión

```json
{
  "agent": "supervisor",
  "method": "monitorear_precios",
  "every": "6h",
  "params": { "ruta": "JFK→LAX", "tope": 500 }
}
```

## Agentes IA nativos (futuro)

El mismo agente, con LLM en vez de código fijo:

```python
class CounterAgent:
    llm = Anthropic Claude / GPT-4
    tools = [cheapoair_search, sri_facturar, ...]
    # El LLM decide qué herramienta llamar según la intención del usuario
}
```
