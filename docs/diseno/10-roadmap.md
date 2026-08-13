# WebScraper — Roadmap

| # | Tarea | Depende | Estado |
|---|-------|---------|--------|
| 1 | Feature-first scrapers (SRI, CheapOair) | — | ✅ |
| 2 | `shared/auth/google.py` (Google OAuth reusable) | 1 | ✅ |
| 3 | Agents: Counter, Supervisor, Director | 1 | ⏳ Pendiente |
| 4 | UserContext + AuthMiddleware | 3 | ⏳ Pendiente |
| 5 | AuditPort + adapters (Supabase, SQLite) | 4 | ⏳ Pendiente |
| 6 | Gateway: unificar rutas bajo `/api/v1/` | 4 | ⏳ Pendiente |
| 7 | Scrapers de vuelos (Expedia, Kayak, Google Flights) | 1 | ⏳ Pendiente |
| 8 | Notificaciones (Email / WhatsApp) | — | 🔮 Post-MVP |
| 9 | Dashboard Svelte 5 | — | 🔮 Post-MVP |
| 10 | Agentes IA nativos (LLM + tool calling) | 3 | 🔮 Post-MVP |
| 11 | Microservicios (containers independientes) | — | 🔮 Futuro |
