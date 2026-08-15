# API Contracts

Contratos formales de las APIs del sistema: endpoints, requests, responses, errores y ejemplos.

## Contenido esperado

- Especificación de cada endpoint (método, path, parámetros)
- Request body: campos, tipos, validaciones
- Response: estructura, códigos de estado
- Errores: catálogo de códigos y mensajes
- Ejemplos de uso (curl / httpie)

## Convención

Un archivo por dominio funcional:
- `scraper-api.md` → endpoints de scrapers
- `agent-api.md` → endpoints de agentes
- `gateway-api.md` → gateway, auth, audit

## Herramienta responsable

Agente BA (Kiro) define los contratos.
OpenCode los implementa desde aquí.
