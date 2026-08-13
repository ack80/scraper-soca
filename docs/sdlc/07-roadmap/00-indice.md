# Roadmap

| # | Tarea | SDLC Fase | Depende | Estado |
|---|-------|-----------|---------|--------|
| 1 | Feature-first scrapers (SRI, CheapOair) | Code | — | ✅ |
| 2 | `shared/auth/google.py` (Google OAuth reusable) | Code | 1 | ✅ |
| 3 | CounterAgent: scatter-gather, estrategias | Design/Code | 1 | ⏳ |
| 4 | UserContext + AuthMiddleware | Design/Code | 3 | ⏳ |
| 5 | AuditPort + adapters (Supabase, SQLite) | Design/Code | 4 | ⏳ |
| 6 | Gateway rutas `/api/v1/` | Code | 4 | ⏳ |
| 7 | SupervisorAgent: monitoreo recurrente | Design/Code | 4 | ⏳ |
| 8 | DirectorAgent: analytics | Design/Code | 5 | ⏳ |
| 9 | Scrapers Expedia, Kayak, Google Flights | Code | 1 | ⏳ |
| 10 | Notificaciones Email / WhatsApp | Code | 5 | 🔮 |
| 11 | Dashboard Svelte 5 | Code | 6 | 🔮 |
| 12 | Agentes IA nativos (LLM + tools) | Code | 3 | 🔮 |
| 13 | Docker + CI/CD | Deploy | 5 | 🔮 |

## Leyenda

| Símbolo | Significado |
|---------|-------------|
| ✅ | Completado |
| ⏳ | Pendiente |
| 🔮 | Post-MVP / Futuro |
