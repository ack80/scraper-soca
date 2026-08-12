"""Utilidades compartidas: constantes ANSI, slugify."""
import re
import unicodedata

# ── Símbolos unificados ──────────────────────────────────────────────────────
# Un solo lugar para ajustar símbolos o añadir soporte ANSI fallback.
# Símbolos base (no emoji) usados preferentemente para evitar rotura
# en terminales sin fuente emoji.
SYM_OK     = '✔'   # éxito / completado
SYM_ERR    = '✗'   # error / fallo
SYM_WARN   = '⚠'   # advertencia
SYM_ARROW  = '→'   # navegación / flujo
SYM_RESUME = '↷'   # reanudación / continuación
SYM_FLAG   = '🏁'  # finalización / ETA
SYM_CHART  = '📊'  # progreso
SYM_SAVE   = '💾'  # guardado / exportación
SYM_NEW    = '🆕'  # nuevo / sin extracciones previas
SYM_WAIT   = '⌛'  # pendiente / espera
SYM_SPEED  = '⚡'  # velocidad

# ── Colores ANSI ────────────────────────────────────────────────────────────
RESET = '\033[0m'
BOLD = '\033[1m'
GREEN = '\033[32m'
YELLOW = '\033[33m'
CYAN = '\033[36m'
MAGENTA = '\033[35m'
RED = '\033[31m'


def slugify(value: str) -> str:
    """Convierte un texto arbitrario en un slug seguro para nombres de archivo."""
    if not value:
        return 'sin-sede'
    value = unicodedata.normalize('NFKD', str(value))
    value = value.encode('ascii', 'ignore').decode('ascii')
    value = value.strip().lower()
    value = re.sub(r'[^a-z0-9]+', '-', value)
    value = re.sub(r'-{2,}', '-', value)
    return value.strip('-') or 'sin-sede'
