# Capas

```
┌─────────────────────────────────────────┐
│            API Gateway                  │
│  Auth → Audit → Router → RateLimit      │
├─────────────────────────────────────────┤
│              Agents                     │
│  Counter  │  Supervisor  │  Director     │
├─────────────────────────────────────────┤
│              Scrapers                   │
│  SRI  │  CheapOair  │  Expedia (fut.)  │
├─────────────────────────────────────────┤
│              Adapters                   │
│  DB (SQLite/Supabase)  Browser  Notifier│
└─────────────────────────────────────────┘
```

## Relaciones

- **Gateway** conoce a **Agents** → los invoca por rol
- **Agent** conoce a **Scrapers** → los orquesta
- **Scraper** conoce a **Adapters** → los usa para navegar, persistir, notificar
- Ninguna capa superior conoce implementaciones concretas de la inferior

## Flujo de petición

```
Request → Gateway → AuthMiddleware → UserContext → Audit → Agent → Scraper(s) → Adapters → Response
```
