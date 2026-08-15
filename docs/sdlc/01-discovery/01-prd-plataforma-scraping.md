# PRD — Plataforma de Scraping con Agentes

> **BORRADOR** — Documento de trabajo. Se itera aquí hasta aprobación.
> Cuando el PO aprueba, el contenido consolidado pasa a `output/prd-v1.md`.
> No usar este archivo como referencia para implementación.

## Contexto

Las agencias de viajes necesitan consultar múltiples fuentes (OTAs, SRI)
para cotizar, facturar y monitorear precios. Hoy lo hacen manualmente,
sitio por sitio, perdiendo tiempo y cometiendo errores.

## Usuarios afectados

| Usuario | Problema actual | Lo que necesita |
|---------|----------------|-----------------|
| Counter | Cotiza en 3-5 sitios manualmente | Un solo comando que consulte todos en paralelo |
| Supervisor | Monitorea precios a ojo | Alertas automáticas cuando baja de un umbral |
| Director | Consolida datos en Excel manualmente | Dashboard con tendencias y márgenes |

## Features

### Counter Agent
- Buscar vuelos en 1 o N OTAs en paralelo
- Estrategia `first`: responde con el primer resultado disponible
- Estrategia `all`: espera todos y consolida
- Consultar estado de búsqueda asíncrona por `job_id`

### Supervisor Agent
- Monitorear precios de rutas recurrentes cada N horas
- Notificar cuando el precio baja de un umbral configurado
- Reporte diario de comisiones y bookings

### Director Agent
- Tendencias de rutas más buscadas
- Análisis de márgenes por ruta y OTA

### Scrapers
- SRI: login, consulta por período y tipo, descarga de PDFs
- CheapOair: login Google OAuth, búsqueda de vuelos
- Extensible: agregar Expedia, Kayak, Google Flights sin tocar el core

### Gateway
- Único punto de entrada para todos los agentes
- Autenticación por API key / JWT
- Auditoría de toda operación
- Rutas síncronas (respuesta inmediata) y asíncronas (202 + job_id)

## Fuera de alcance (v1)

- Frontend / dashboard visual
- Integración con sistemas contables
- Reservas y emisión de tickets (solo cotización)
- Agentes con LLM / function calling

## Criterios de aceptación

- [ ] Counter puede buscar en CheapOair y SRI desde un solo comando CLI
- [ ] Los resultados se exportan a CSV con datos normalizados
- [ ] El Gateway autentica y audita cada request
- [ ] Agregar un nuevo scraper no requiere modificar archivos existentes
- [ ] Los adapters de DB son intercambiables via `.env`
