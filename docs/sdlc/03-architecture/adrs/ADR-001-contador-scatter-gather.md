# ADR-001: CounterAgent con Scatter-Gather

**Estado:** Pendiente de implementación  
**Fecha:** 2026-07-22  
**Decisores:** @rujanad  

## Contexto
El sistema necesita buscar vuelos en N OTAs (Expedia, Kayak, Google Flights, CheapOair) en paralelo. Cada scraper expone `search(params) -> ScraperResult`. El CounterAgent debe coordinar estas búsquedas y consolidar resultados.

## Decisión
Patrón **Scatter-Gather** con dos estrategias configurables:

- **`first`**: retorna el primer resultado exitoso; cancela los demás. Uso típico: el usuario quiere la respuesta más rápida.
- **`all`**: espera a todos los scrapers; consolida y desduplica resultados. Uso típico: comparación de precios exhaustiva.

El agente recibe `List[str]` de scraper names y usa `asyncio.gather()` con cancelación selectiva para `first`.

## Consecuencias
- Positivas: desacopla orquestación de scrapers; reutiliza `AbstractScraper`; fácil añadir nuevos OTAs.
- Negativas: `first` requiere manejo cuidadoso de cancelación (tareas a medio ejecutar); `all` aumenta latencia al tiempo del scraper más lento.
- Riesgo: timeouts — cada scraper debe tener timeout interno configurable.
