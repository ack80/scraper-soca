# PRD — Agentes

## Counter Agent

| Feature | Descripción |
|---------|-------------|
| Cotizar vuelo | Buscar en 1 o N OTAs. Estrategia: first (más rápido) o all (consolidar) |
| Facturar servicio | Emitir comprobante SRI contra un cliente |
| Consultar estado | Ver resultado de una búsqueda async por job_id |

Flujo cotizar:
1. Usuario ingresa origen, destino, fecha, fuentes (opcional), estrategia (opcional)
2. Agente dispara búsqueda en paralelo contra las fuentes seleccionadas
3. Si estrategia = first: responde con el primer resultado disponible
4. Si estrategia = all: espera todas, consolida, responde
5. Guarda trazabilidad en auditoría

## Supervisor Agent

| Feature | Descripción |
|---------|-------------|
| Monitorear precios | Cada N horas, buscar ruta y notificar si baja de X |
| Reporte diario | Comisiones por vendedor, bookings del día |

## Director Agent

| Feature | Descripción |
|---------|-------------|
| Tendencias | Rutas más buscadas, temporada alta/baja |
| Márgenes | Costo vs precio por ruta y OTA |
