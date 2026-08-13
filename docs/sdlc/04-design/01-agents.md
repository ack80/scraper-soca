# Design — Agents

## CounterAgent

```python
class CounterAgent:
    async def cotizar_vuelo(self, ctx: UserContext, params: dict) -> Cotizacion:
        """
        params:
          - origin: str
          - destination: str
          - depart_date: str
          - return_date: str (opcional)
          - sources: list[str] (opcional, default: todas)
          - strategy: "first" | "all" (opcional, default: "first")
        """
        sources = params.pop("sources", ALL_OTAS)
        strategy = params.pop("strategy", "first")
        scrapers = [get(n) for n in sources if get(n)]

        tasks = {s.name: s.search(params) for s in scrapers}

        if strategy == "first":
            done, pending = await asyncio.wait(tasks.values(), return_when=FIRST_COMPLETED, timeout=45)
            for t in pending: t.cancel()
            for t in done:
                result = t.result()
                if result and result.data:
                    return self._publicar(ctx, result)
            raise NoResultsError("Sin resultados")

        # all
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        consolidado = consolidate([r for r in results if isinstance(r, ScraperResult)])
        return self._publicar(ctx, consolidado)
```

## Publicación de hallazgos

```python
async def _publicar(self, ctx: UserContext, result: ScraperResult) -> Cotizacion:
    await audit.log(ctx, "cotizar", result.source, result.data)
    await db.save("cotizaciones", {"user": ctx.user_id, "data": result.data})
    return Cotizacion(vuelos=result.data)
```
