# web-scraper

Plataforma de scraping con agents, SRI, CheapOair y ecosistema AI para desarrollo.

> Este repositorio contiene:
> - **worldclass_scraper** (legacy): extracción de contratos World Class y Discovery
> - **webscraper** (nuevo): plataforma genérica de scraping con agents, SRI, CheapOair
>
> Documentación del producto en `docs/sdlc/`, contexto IA en `_memory/`. Guía para agentes en `AGENTS.md`.

Automatiza la extracción de contratos desde las plataformas World Class y Discovery y los exporta a CSV o Excel. Diseñado como scraper genérico — añadir un nuevo sitio requiere solo crear un archivo de schema.

## Inicio rápido

```bash
uv sync
uv run playwright install
cp .env.example .env   # rellena tus credenciales
uv run python main.py
```
## Estructura del proyecto

```
scrapping/
├── main.py                              # Punto de entrada (thin wrapper sobre cli)
├── scripts/
│   ├── migrate_indexes.py               # Migra CSVs existentes a índices JSON
│   ├── fix_migrated_pages.py            # Calcula ultima_pagina en índices migrados
│   ├── reprocess_empty.py               # Re-extrae filas con campos vacíos
│   ├── recover_failed.py                # Reprocesa contratos fallidos del errors.log
│   ├── debug_contract.py                # Inspecciona una URL de contrato
│   └── explore_site.py                  # Exploración/diagnóstico del sitio
├── src/worldclass_scraper/
│   ├── cli.py                           # Parser CLI (--mode dinámico desde REGISTRY)
│   ├── config.py                        # Solo parámetros de runtime e infraestructura
│   ├── scraper.py                       # Orquestador principal
│   ├── schemas/                         # Un archivo por sitio — única fuente de verdad del sitio
│   │   ├── __init__.py                  # REGISTRY: {nombre: schema}
│   │   ├── worldclass.py                # WorldclassSchema
│   │   └── discovery.py                 # DiscoverySchema
│   └── modules/
│       ├── schema.py                    # FieldSpec + BaseContractSchema (interfaz)
│       ├── auth.py                      # Login, gestión de sesión, ensure_authenticated
│       ├── browser.py                   # Ciclo de vida del navegador Playwright
│       ├── concurrency.py               # Control adaptativo de concurrencia
│       ├── exporters.py                 # AbstractExporter, ExcelExporter, ExportOrchestrator
│       ├── extractors.py                # Extracción guiada por schema
│       ├── filters.py                   # Aplicación de filtros y paginación
│       ├── logging.py                   # Logger estructurado a archivo
│       ├── progress.py                  # Barra de progreso + TimeEstimator (ETA)
│       ├── retry.py                     # RetryPolicy con backoff exponencial + jitter
│       ├── audit.py                     # Análisis post-ejecución de logs
│       └── utils.py                     # slugify, constantes ANSI
├── tests/                               # 257 tests unitarios
└── docs/                                # Documentación adicional
```
## Configuración

La única fuente de verdad para parámetros de entorno es `.env`:

```bash
cp .env.example .env
```
Credenciales (obligatorias):

```env
WORLDCLASS_EMAIL=tu_email@ejemplo.com
WORLDCLASS_PASSWORD=tu_password
DISCOVERY_EMAIL=tu_email@ejemplo.com
DISCOVERY_PASSWORD=tu_password
```
Parámetros de infraestructura (opcionales):

```env
CONCURRENCY=4                  # workers paralelos
PAGE_NAVIGATION_TIMEOUT=40000  # ms
PAGE_ACTION_TIMEOUT=20000      # ms
PAGE_READY_STATE_TIMEOUT=15000 # ms
TIMING_FACTOR=1.0              # multiplica todos los delays
EXPORT_CSV=true
EXPORT_XLSX=false
AUTO_REDUCE_ON_ERRORS=true     # reduce concurrencia al detectar errores
AUTO_RECOVERY=true             # recupera concurrencia cuando se estabiliza
```

> Qué extraer y cuántos contratos procesar va en flags CLI, no en `.env`.

## CLI — flags disponibles

```
--mode          Sitio a procesar. Los valores disponibles se leen del REGISTRY
                automáticamente. Actualmente: worldclass | discovery | todos
--sede          Sede a procesar (default: sede por defecto del schema)
--estado        Estado a extraer. Sin valor: procesa todos
--limit N       Máximo de contratos por estado. 0 = todos (default: 0)
--resume        Reanuda desde índices JSON de progreso. Muestra tabla de estado
                antes de arrancar y salta páginas ya procesadas
--csv           Exportar a CSV
--xlsx          Exportar a Excel
--timing-factor Multiplica todos los delays solo para esta ejecución
--no-headless   Mostrar el navegador (útil para depurar)
--check-server  Verificar que el servidor responde antes de arrancar
--contract-url  URL de un contrato específico para extracción directa
--output-dir    Directorio de salida (default: output/<mode>)
--log-dir       Directorio de logs  (default: logs/<mode>)
```
## Sedes disponibles

### World Class

| Sede | Valor para `--sede` |
|---|---|
| Santo Domingo | `WC - Santo domingo` |
| Guayaquil (legacy) | `WC- - Guayaquil` |
| Guayaquil | `WCG - GUAYAQUIL` |
| World Class Norte | `WN - worldclass norte` |
| Naselloril | `OCN - NASELLORIL` |
| OCT Hotels | `WCS - OCT HOTELS` |
| Los Cuates | `WCQ - Los cuates` |
| Restaurante | `WCU - RESTAURANTE` |

### Discovery

| Sede | Valor para `--sede` |
|---|---|
| Moreria | `DC - Moreria` |
| Prueba | `PR - PRUEBA` |
| Rapivisa | `PPR - RAPIVISA` |

## Ejemplos de uso

```bash
# Extracción completa WorldClass
uv run python main.py --mode worldclass --csv

# Sede y estado específico con resume
uv run python main.py --mode worldclass --sede 'WCG - GUAYAQUIL' --estado CASH --csv --resume --timing-factor 0.8

# Discovery sede Rapivisa
uv run python main.py --mode discovery --sede 'PPR - RAPIVISA' --estado CASH --csv

# Ambos sitios
uv run python main.py --mode todos --csv

# Contrato directo
uv run python main.py --mode worldclass --contract-url https://worldclass.systemsoca.com/vercontrato/1234 --csv

# Navegador visible para depurar
uv run python main.py --mode worldclass --no-headless
```
## Resume — reanudar extracciones incompletas

```bash
# Primera ejecución (extrae lo que pueda)
uv run python main.py --mode worldclass --csv

# Si fue la primera vez con código viejo (sin índices), migrar primero:
uv run python scripts/migrate_indexes.py

# Reanudar — muestra tabla de progreso y extrae solo lo que falta
uv run python main.py --mode worldclass --csv --resume
```
Al arrancar con `--resume` el dashboard muestra:

```
 PROGRESO PREVIO  (--resume)
  Estado           Sede               Extraídos  Páginas    Estado
  CASH             WCG - GUAYAQUIL         300   20/68      ⏳ págs 21-68 pendientes
  GASTO LEGAL      WCG - GUAYAQUIL         300   20/68      ⏳ págs 21-68 pendientes
  CERO             WC - SANTO DOMINGO      100   7/7        ✓ completo
```
## Scripts de utilidad

```bash
# Re-extraer filas con campos obligatorios vacíos (ambos sitios)
uv run python scripts/reprocess_empty.py
uv run python scripts/reprocess_empty.py --mode worldclass
uv run python scripts/reprocess_empty.py --dry-run   # solo reportar

# Recuperar contratos fallidos del log
uv run python scripts/recover_failed.py --mode worldclass
uv run python scripts/recover_failed.py --mode discovery

# Diagnosticar un contrato específico
uv run python scripts/debug_contract.py --url https://worldclass.systemsoca.com/vercontrato/1234
```
## Salidas

- CSV / Excel en `output/<mode>/<sede-slug>/reports/`
- Índices de progreso en `output/<mode>/<sede-slug>/reports/<sede>_<estado>_index.json`
- Logs en `logs/<mode>/errors.log` y `logs/<mode>/run_summary.log`
- Capturas de depuración en `output/<mode>/debug/` y `output/<mode>/screenshots/`

## Esquema de columnas exportadas

Los campos del contrato se definen en `schemas/<sitio>.py`. Los campos obligatorios son:

| Campo | Obligatorio | Descripción |
|---|---|---|
| `Numero_Contrato` | ✅ | Identificador del contrato |
| `Fecha_Creacion` | ✅ | Fecha de creación |
| `Sede` | ✅ | Sede canónica normalizada |
| `Estado_Contrato` | ✅ | Estado normalizado (`PROCE`, `CASH`, `CERO`, `GASTO LEGAL`, `SEPARACION`, `PEDDING`) |
| `Nombre_Titular` | ✅ | Nombre del titular |
| `Apellido_Titular` | ✅ | Apellido del titular |
| `Cedula_Titular` | ✅ | Cédula del titular |
| `Celular_Titular` | — | Celular del titular |
| `Email_Titular` | — | Email del titular |
| `Nombre_Cotitular` | — | Nombre del cotitular |
| `Apellido_Cotitular` | — | Apellido del cotitular |
| `Cedula_Cotitular` | — | Cédula del cotitular |
| `Celular_Cotitular` | — | Celular del cotitular |
| `Email_Cotitular` | — | Email del cotitular |
| `Valor_Contrato` | — | Valor total del contrato |
| `Cuota_Inicial` | — | Cuota inicial |
| `Pago_Inicial` | — | Pago inicial total |
| `Cuotas_Saldo_Inicial` | — | Número de cuotas saldo inicial |
| `Fecha_Primer_Pago_Inicial` | — | Fecha primer pago inicial |
| `Cuotas_Saldo_Restante` | — | Número de cuotas saldo restante |
| `Fecha_Primer_Pago_Restante` | — | Fecha primer pago restante |
| `Comentario` | — | Historial de comentarios |
## Añadir un nuevo sitio

```bash
# 1. Crear el schema
# src/worldclass_scraper/schemas/tusasalud.py
# → Heredar de BaseContractSchema, definir fields, estados, sedes, normalización

# 2. Registrarlo en schemas/__init__.py
# from worldclass_scraper.schemas.tusasalud import TuSaludSchema
# REGISTRY['tusasalud'] = TuSaludSchema()

# 3. Credenciales en .env
# TUSASALUD_EMAIL=...
# TUSASALUD_PASSWORD=...

# 4. Usar
uv run python main.py --mode tusasalud --csv
```
Sin tocar el scraper, el CLI, ni los scripts de utilidad.

## Análisis de logs

```python
from worldclass_scraper.modules.audit import audit_logs, format_report
print(format_report(audit_logs('logs/worldclass')))
```
## Tests

```bash
uv run pytest -q        # 257 tests
uv run pytest -v        # con detalle
```
## Dependencias

```bash
uv sync                      # instalar
uv run playwright install    # instalar Chromium
```
## Documentación adicional

- [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md)
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)
- [docs/DYNAMIC_BACKOFF_RECOVERY.md](docs/DYNAMIC_BACKOFF_RECOVERY.md)
