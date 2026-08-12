# Especificaciones de scrapers

## SRI

Extraer comprobantes electrónicos del portal SRI en línea.

| Aspecto | Especificación |
|---------|---------------|
| Login | RUC + password |
| Consulta | Por año, mes, día y tipo de comprobante |
| Salida | CSV + PDFs (RIDE) |
| Autenticación | Perfil persistente de Chrome |

Ver detalle en `docs/sdlc/01-prd/02-scrapers.md` y RFs en `docs/sdlc/02-requirements/01-funcionales.md`.

## CheapOair

Buscar vuelos en CheapOair usando sesión autenticada con Google OAuth.

| Aspecto | Especificación |
|---------|---------------|
| Login | Google OAuth vía shared/auth/google.py |
| Búsqueda | Origen, destino, fecha ida, fecha vuelta |
| Estrategia | Soportar first (rápido) y all (consolidar) |
| Autenticación | Perfil persistente de Chrome + credenciales en .env |

## Futuros

| Scraper | Prioridad |
|---------|-----------|
| Expedia | Alta |
| Kayak | Alta |
| Google Flights | Alta |
