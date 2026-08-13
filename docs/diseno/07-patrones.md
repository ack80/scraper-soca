# WebScraper — Patrones

## Scatter-Gather (Fan-Out)

Un counter puede buscar el mismo vuelo en N OTAs en paralelo. El agente dispara todas y decide cómo consolidar.

**Opcional:** cada petición elige qué OTAs consultar (una, varias o todas) y la estrategia.

```python
ALL_OTAS = ["cheapoair", "expedia", "kayak", "google_flights"]

async def buscar_vuelo(self, ctx: UserContext, params: dict) -> Cotizacion:
    sources = params.pop("sources", ALL_OTAS)  # opcional: elige cuáles
    scrapers = [get(n) for n in sources if get(n)]
    if not scrapers:
        raise ValueError("Ninguna fuente disponible")

    strategy = params.pop("strategy", "first")  # first | all
    tasks = {s.name: s.search(params) for s in scrapers}

    if strategy == "first":
        done, pending = await asyncio.wait(
            tasks.values(), return_when=FIRST_COMPLETED, timeout=45
        )
        for t in pending:
            t.cancel()
        for t in done:
            result = t.result()
            if result and result.data:
                return self._publicar(result)
        raise NoResultsError("Ninguna OTA encontró vuelos")

    # strategy == "all": esperar todas y consolidar
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    consolidado = consolidate([r for r in results if isinstance(r, ScraperResult)])
    return self._publicar(consolidado)
```

## Estrategias

| strategy | Comportamiento |
|----------|----------------|
| `first`  | La primera OTA que responde gana. Cancela el resto. |
| `all`    | Espera todas. Consolida y deduplica resultados. |
