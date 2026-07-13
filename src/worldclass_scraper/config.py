"""Configuración de runtime del scraper.

Solo contiene parámetros de infraestructura: timeouts, concurrencia,
exportación, logging. Todo lo específico de cada sitio (credenciales,
estados, sedes, campos) vive en worldclass_scraper/schemas/.

La lista SITIOS se construye dinámicamente desde el REGISTRY de schemas
para que añadir un nuevo sitio solo requiera crear su schema.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv('.env')
except ImportError:
    pass


def _env_bool(name, default=False):
    return str(os.getenv(name, str(default))).strip().lower() in ('1', 'true', 'yes', 'on')


def _env_int(name, default):
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _env_float(name, default):
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


# ── Identificación del archivo .env ──────────────────────────────────────────
ENV_FILE = '.env'

# ── Rutas de login y contratos (iguales en todos los sitios) ─────────────────
LOGIN_PATH     = os.getenv('LOGIN_PATH',     '/login')
CONTRATOS_PATH = os.getenv('CONTRATOS_PATH', '/contratos')

URLS = {
    'login':     LOGIN_PATH,
    'contratos': CONTRATOS_PATH,
}

# ── Timeouts de Playwright (ms) ───────────────────────────────────────────────
PAGE_NAVIGATION_TIMEOUT  = _env_int('PAGE_NAVIGATION_TIMEOUT',  60000)
PAGE_ACTION_TIMEOUT      = _env_int('PAGE_ACTION_TIMEOUT',      30000)
PAGE_READY_STATE_TIMEOUT = _env_int('PAGE_READY_STATE_TIMEOUT', 15000)

# ── Política de reintentos ────────────────────────────────────────────────────
RETRY_BASE_DELAY = _env_float('RETRY_BASE_DELAY', 2.0)
RETRY_MAX_DELAY  = _env_float('RETRY_MAX_DELAY',  30.0)
RETRY_JITTER     = _env_float('RETRY_JITTER',     0.25)
MAX_RETRIES      = _env_int('MAX_RETRIES', 2)

# ── Directorios ───────────────────────────────────────────────────────────────
LOG_DIR    = os.getenv('LOG_DIR',    'logs')
OUTPUT_DIR = os.getenv('OUTPUT_DIR', 'output')
LOG_LEVEL  = os.getenv('LOG_LEVEL',  'INFO')

# ── Comportamiento de ejecución ───────────────────────────────────────────────
TIMING_FACTOR    = _env_float('TIMING_FACTOR', 1.0)
SAVE_EVERY       = _env_int('SAVE_EVERY', 50)
CONCURRENCY      = _env_int('CONCURRENCY', 2)
HEADLESS         = _env_bool('HEADLESS', True)
DEBUG            = _env_bool('DEBUG', False)
MODO             = os.getenv('MODO', 'todos')
SAVE_FAILED_ROWS = _env_bool('SAVE_FAILED_ROWS', True)

# ── Exportación ───────────────────────────────────────────────────────────────
EXPORT_CSV              = _env_bool('EXPORT_CSV',  True)
EXPORT_XLSX             = _env_bool('EXPORT_XLSX', False)
PARTIAL_EXPORT          = _env_bool('PARTIAL_EXPORT', False)
PARTIAL_FORMAT          = os.getenv('PARTIAL_FORMAT', 'csv').strip().lower()
EXCEL_COMBINADO         = _env_bool('EXCEL_COMBINADO', True)
EXCEL_COMBINADO_FILENAME = os.getenv('EXCEL_COMBINADO_FILENAME', 'contratos_todos.xlsx')

# ── Control adaptativo de concurrencia ───────────────────────────────────────
AUTO_REDUCE_ON_ERRORS    = _env_bool('AUTO_REDUCE_ON_ERRORS', True)
ERROR_THRESHOLD          = _env_int('ERROR_THRESHOLD', 10)
MIN_CONCURRENCY          = _env_int('MIN_CONCURRENCY', 1)
CONCURRENCY_REDUCTION_STEP = _env_int('CONCURRENCY_REDUCTION_STEP', 1)
AUTO_RECOVERY            = _env_bool('AUTO_RECOVERY', True)
STABLE_THRESHOLD         = _env_int('STABLE_THRESHOLD', 20)
RECOVERY_STEP            = _env_int('RECOVERY_STEP', 1)
MAX_CONCURRENCY          = _env_int('MAX_CONCURRENCY', 8)

# ── SITIOS: construido dinámicamente desde el REGISTRY ───────────────────────
# Nunca editar esta lista a mano. Para añadir un sitio: crear schemas/<nombre>.py

def _build_sitios():
    from worldclass_scraper.schemas import REGISTRY
    return [schema.as_site_config() for schema in REGISTRY.values()]


SITIOS = _build_sitios()

# ── Selectores globales (usados por FilterManager y AuthManager) ──────────────
SELECTORS = {
    'email':         os.getenv('SELECTOR_EMAIL',    'input[type="email"], input#email'),
    'password':      os.getenv('SELECTOR_PASSWORD', 'input[type="password"], input#password'),
    'submit':        os.getenv('SELECTOR_SUBMIT',   'button[type="submit"], input[type="submit"]'),
    'sede':          os.getenv('SELECTOR_SEDE',     'select#bus_sede'),
    'fecha_inicial': os.getenv('SELECTOR_FECHA_INICIAL', 'input#bus_f1'),
    'fecha_final':   os.getenv('SELECTOR_FECHA_FINAL',   'input#bus_f2'),
    'estado':        os.getenv('SELECTOR_ESTADO',   'select#bus_estado'),
    'buscar':        os.getenv('SELECTOR_BUSCAR',   'button[onclick*="buscarXcs"]'),
    'contrato_link': os.getenv('SELECTOR_CONTRATO_LINK', 'a[href*="/vercontrato/"]'),
}

# ── Compatibilidad hacia atrás (scraper.py usa EMAIL/PASSWORD para instanciar) ─
# Se usan las credenciales del primer sitio registrado como default de arranque.
# El scraper las sobreescribe correctamente por sitio en el loop principal.
EMAIL    = SITIOS[0]['email']    if SITIOS else ''
PASSWORD = SITIOS[0]['password'] if SITIOS else ''
