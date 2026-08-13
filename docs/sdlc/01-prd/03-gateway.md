# PRD — Gateway

| Feature | Descripción |
|---------|-------------|
| Único punto de entrada | Todo request pasa por el gateway |
| Autenticación | API key / JWT → UserContext |
| Auditoría | Toda operación queda trazada |
| Rate limiting | Control de frecuencia por usuario/rol |
| Rutas sincrónicas | Cotización en línea, respuesta inmediata |
| Rutas asíncronas | Búsqueda pesada → 202 Accepted + job_id |
