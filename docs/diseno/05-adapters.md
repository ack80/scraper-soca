# WebScraper — Adapters

Implementaciones concretas de los puertos. Son intercambiables sin tocar scrapers ni agents.

## Database

| Adapter | Puerto | Uso |
|---------|--------|-----|
| `sqlite.py` | DatabasePort | Dev / local |
| `supabase.py` | DatabasePort | Producción |

Ejemplo de switch: cambiar `db_type=supabase` y `supabase_url/key` en `.env`.

## Browser

| Adapter | Puerto | Uso |
|---------|--------|-----|
| `playwright.py` | BrowserPort | Navegación headless/full |

Soporta perfiles persistentes (user_data_dir) para mantener sesiones entre ejecuciones.

## Notifier

| Adapter | Puerto | Uso |
|---------|--------|-----|
| `email.py` | NotifierPort | Notificaciones SMTP |
| `whatsapp.py` | NotifierPort | Placeholder (post-MVP) |

## Contrato

Cada adapter implementa el puerto correspondiente. No agrega lógica de negocio. Si un adapter falla, se reemplaza por otro que implemente el mismo puerto.
