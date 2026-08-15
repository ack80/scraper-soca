# RFC — Agente AYAX: Inteligencia de Precios y Automatización de Vuelos

**Estado:** 💡 Propuesta — pendiente de aprobación  
**Fecha:** 2026-08-15  
**Sistema objetivo:** AYAX (`ayax.kontroltravel.com`) — GDS interno de la agencia  
**Autor:** PO (Kiro)

---

## Contexto

La agencia usa AYAX como sistema principal para cotizar y reservar vuelos aéreos.
AYAX es un GDS web con login propio (usuario, clave y captcha).

El sistema ya hace bien su trabajo: búsqueda de vuelos, cotizaciones, reservas.
El valor no está en reemplazar lo que hace — está en lo que **no hace**:
no recuerda histórico de precios, no alerta cambios, no procesa lotes,
no compara fuentes y no tiene inteligencia sobre cuándo comprar.

---

## Usuarios afectados

| Usuario | Pain point actual |
|---------|-------------------|
| Counter | Busca rutas una por una manualmente, no sabe si el precio es bueno o malo históricamente |
| Supervisor | Revisa precios manualmente cada día, no tiene alertas automáticas |
| Director | No tiene visibilidad de tendencias de precios ni patrones de demanda |

---

## Features propuestos

### F-01 — Cotización por lotes ⚡
**Problema:** Un cliente pide 15 rutas. El Counter las busca una por una, tarda 30-45 min.  
**Solución:** El Counter sube un CSV con las rutas, el agente las busca en paralelo y devuelve un Excel con todas las opciones en < 3 minutos.  
**Impacto:** Alto — reduce trabajo repetitivo inmediatamente.

### F-02 — Monitoreo de precios y alertas 🔔
**Problema:** El Counter no sabe cuándo el precio de una ruta es conveniente. Revisa manualmente.  
**Solución:** El Supervisor configura rutas a monitorear con umbral de precio. El agente busca periódicamente y manda notificación (WhatsApp/email) cuando el precio baja del umbral.  
**Impacto:** Alto — el Counter compra en el momento óptimo.

### F-03 — Inteligencia histórica de precios 🧠
**Problema:** AYAX muestra el precio de hoy pero no el contexto histórico.  
**Solución:** El agente guarda histórico de precios por ruta. Al cotizar, responde: "Este precio está $120 más barato que el promedio de los últimos 30 días" o "Históricamente este precio sube 20% en los próximos 5 días".  
**Impacto:** Medio — mejora la calidad de la decisión de compra.

### F-04 — Reporte diario automático 📈
**Problema:** El Director no tiene visibilidad de tendencias sin revisar AYAX manualmente.  
**Solución:** Cada mañana el Director recibe un reporte automático: rutas más buscadas, variación de precios, oportunidades del día.  
**Impacto:** Medio — visibilidad sin trabajo manual.

### F-05 — Asistente de voz / lenguaje natural 🎙️
**Problema:** Llenar el formulario de AYAX es repetitivo y lento.  
**Solución:** El Counter dice "busca Guayaquil a Cancún para el 15 de noviembre, 2 adultos, presupuesto $600" — el agente interpreta, busca, compara con histórico y responde con las mejores opciones.  
**Impacto:** Alto a largo plazo — requiere integración LLM (post-MVP).

### F-06 — Comparación multi-GDS 📊
**Problema:** AYAX usa un solo GDS. Si hay otras fuentes disponibles, el Counter no las compara.  
**Solución:** Para la misma búsqueda, el agente consulta múltiples fuentes y presenta la comparación.  
**Impacto:** Alto — depende de acceso a otros GDS.

---

## Priorización sugerida

| Prioridad | Feature | Justificación |
|-----------|---------|---------------|
| 🥇 MVP | F-01 Cotización por lotes | Impacto inmediato, implementación directa |
| 🥇 MVP | F-02 Alertas de precio | Impacto inmediato, complementa F-01 |
| 🥈 v1.1 | F-03 Inteligencia histórica | Requiere acumular datos primero |
| 🥈 v1.1 | F-04 Reporte diario | Se construye sobre F-03 |
| 🥉 Post-MVP | F-05 Voz / LLM | Requiere integración LLM |
| 🥉 Post-MVP | F-06 Multi-GDS | Requiere acceso a otros sistemas |

---

## Preguntas abiertas (a responder antes de aprobar)

- [ ] ¿AYAX tiene API REST? Si sí, no necesitamos Playwright para los lotes.
- [ ] ¿El login de AYAX soporta múltiples sesiones simultáneas? (necesario para scatter-gather)
- [ ] ¿El captcha de AYAX es reCAPTCHA o propio? (afecta la viabilidad del scraping)
- [ ] ¿Qué canal prefiere el Counter para recibir alertas: WhatsApp, email, ambos?
- [ ] ¿El Director quiere el reporte diario a qué hora?

---

## Dependencias técnicas

- `BrowserScraper` + `BaseScraperSchema` — ya implementados ✅
- `CounterAgent` scatter-gather — ya implementado ✅
- `NotifierPort` (email/WhatsApp) — pendiente ⏳
- `DatabasePort` para histórico de precios — pendiente ⏳
- Nuevo scraper: `AyaxScraper(BrowserScraper)` — pendiente ⏳

---

## Próximo paso

Cuando se apruebe esta RFC:
1. El agente PO genera el PRD formal en `output/prd-ayax-agent.md`
2. El agente BA genera la especificación funcional en `04-design/`
3. OpenCode implementa el `AyaxScraper`

---
> **Estado:** 💡 Propuesta — invocar `#product-owner` para convertir en PRD
