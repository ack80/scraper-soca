# Design — Adapters

Cada adapter implementa un puerto. Son intercambiables.

## Database

### SQLiteAdapter

- Usa SQLAlchemy async + aiosqlite
- Engine: `sqlite+aiosqlite:///data/webscraper.db`
- Modelos: `ScraperJob`, `ScraperResult`

### SupabaseAdapter

- Usa Supabase SDK
- `create_client(url, key)`
- Operaciones: `table(collection).insert(data).execute()`

## Browser

### PlaywrightAdapter

- `launch_persistent_context()` con perfil persistente
- Soporta headless y modo visible
- Args: `--no-sandbox`, `--disable-blink-features=AutomationControlled`

## Notifier

### EmailNotifier

- SMTP vía `smtplib`
- Soporta TLS opcional
