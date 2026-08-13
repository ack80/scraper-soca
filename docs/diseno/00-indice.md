# WebScraper — Índice de Diseño

## Filosofía

No construimos scrapers. Construimos **agentes de negocio** que usan scrapers como herramientas.

| Capa | Qué es | Quién habla |
|------|--------|-------------|
| **API Gateway** | Único punto de entrada. Auth, audit, rate-limit, routing. | El usuario (counter, supervisor, director) |
| **Agents** | Lógica de negocio por rol. Orquestan scrapers + LLM + lo que venga. | El gateway |
| **Scrapers** | Herramientas de extracción. No saben quién los llama ni para qué. | Los agents |
| **Adapters** | Drivers de infraestructura (DB, browser, email). Intercambiables. | Los scrapers/agents |

## Principios

- **Cada scraper es un plugin autocontenido** (scraper, schema, api, cli). Para agregar uno nuevo, se crea su carpeta y se importa en `scrapers/__init__.py`. No se toca `main.py` ni `shared/`.
- **Los adapters son intercambiables.** SQLite ↔ Supabase es cambiar una línea en `.env`. Email ↔ WhatsApp es cambiar el adapter. El agente no sabe ni le importa.
- **El agente es la unidad de negocio.** No el scraper. Los scrapers son herramientas.
- **Auth + Audit son cross-cutting.** No viven en los scrapers ni en los agents. Viven en el middleware del gateway.
- **Preparado para IA nativa.** La interface del agente (recibir intención, devolver resultado) es la misma con o sin LLM. Agregar function calling después no requiere refactor.

## Archivos

| Archivo | Contenido |
|---------|-----------|
| `01-arquitectura.md` | Capas, estructura de carpetas, decisiones técnicas |
| `02-agents.md` | Counter, Supervisor, Director — roles y flujos |
| `03-scrapers.md` | Plugins: SRI, CheapOair — registro y feature-first |
| `04-shared.md` | Puertos (ports), AbstractScraper, auth/google |
| `05-adapters.md` | DB (SQLite, Supabase), Browser, Notifier |
| `06-gateway.md` | API Gateway, auth, audit, UserContext |
| `07-patrones.md` | Scatter-Gather, estrategias (first / all), sync/async |
| `08-scheduler-workers.md` | Tareas programadas, colas, workers |
| `09-stack.md` | Stack hoy / mañana |
| `10-roadmap.md` | Orden de tareas, dependencias, prioridades |
