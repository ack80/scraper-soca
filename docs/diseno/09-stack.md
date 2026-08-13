# WebScraper — Stack

| Capa | Hoy | Mañana |
|------|-----|--------|
| Gateway | FastAPI (light) | Kong/Traefik + FastAPI backend |
| Auth | API key / token fijo | Supabase Auth / Auth0 + JWT |
| Audit | stdout / SQLite | Supabase audit_log |
| Agents | Clases Python (sin LLM) | Agents con LLM + tool calling |
| Scrapers | Playwright + HTTP | Playwright + HTTP + APIs |
| DB | SQLite (dev) / Supabase | Supabase / PostgreSQL |
| Browser | Playwright persistent | Playwright pool |
| Notifier | Email | Email + WhatsApp |
| Frontend | — | Svelte 5 (post-MVP) |

## Versiones

- Python 3.14+
- FastAPI + Uvicorn
- Playwright
- SQLAlchemy + aiosqlite
- Supabase SDK
- Pydantic + pydantic-settings
