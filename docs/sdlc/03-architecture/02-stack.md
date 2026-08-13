# Stack

| Capa | Hoy | Mañana |
|------|-----|--------|
| Gateway | FastAPI | Kong/Traefik + FastAPI |
| Auth | API key fijo | Supabase Auth / Auth0 + JWT |
| Audit | stdout / SQLite | Supabase audit_log |
| Agents | Clases Python | Clases + LLM tool calling |
| Scrapers | Playwright + HTTP | Playwright + HTTP + APIs |
| DB | SQLite (dev) / Supabase | Supabase / PostgreSQL |
| Browser | Playwright persistent | Playwright pool |
| Notifier | Email | Email + WhatsApp |
| Frontend | — | Svelte 5 (post-MVP) |

## Versiones base

- Python 3.14+
- FastAPI + Uvicorn
- Playwright
- SQLAlchemy + aiosqlite
- Supabase SDK
- Pydantic + pydantic-settings
