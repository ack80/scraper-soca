"""Renderizado de barras de progreso y estimación de tiempo de ejecución."""
from __future__ import annotations

import time
from collections import deque
from datetime import datetime, timedelta
from typing import Optional

from worldclass_scraper.modules.utils import (
    RESET, BOLD, CYAN, GREEN, YELLOW, MAGENTA, RED,
    SYM_ARROW, SYM_SPEED, SYM_WAIT, SYM_FLAG,
)

PROGRESS_BAR_WIDTH = 30


class ProgressRenderer:
    """Responsabilidad única: renderizar barras de progreso ASCII en stdout."""

    def __init__(self, width: int = PROGRESS_BAR_WIDTH) -> None:
        self.width = width

    def render(self, current: int, total: int) -> str:
        """Devuelve la barra como string coloreado. No imprime por sí misma."""
        if total <= 0:
            return ''
        percentage = min(100, max(0, int((current / total) * 100)))
        filled = int((percentage * self.width) / 100)
        empty = self.width - filled
        return f"[{GREEN}{'█' * filled}{RESET}{' ' * empty}] {percentage:3d}%"

    def print_final(self, current: int, total: int) -> None:
        """Imprime la barra final una sola vez al terminar todos los contratos."""
        bar = self.render(current, total)
        label = f"Procesados: {current}/{total}"
        print(f"  {CYAN}{SYM_ARROW} {RESET}{bar} {BOLD}{label}{RESET}")


class TimeEstimator:
    """Estima el tiempo restante basándose en la velocidad real de extracción.

    Usa una ventana deslizante de las últimas N extracciones para calcular
    la velocidad actual (contratos/seg) y proyectar el ETA.

    Uso:
        est = TimeEstimator(total=720)
        est.start()
        # después de cada contrato procesado:
        est.tick()
        print(est.eta_str())
    """

    def __init__(self, total: int, window: int = 20) -> None:
        self.total = total
        self._window = window
        self._done = 0
        self._start_ts: Optional[float] = None
        self._started_at: Optional[datetime] = None
        # ventana deslizante: timestamps de las últimas N extracciones
        self._ticks: deque[float] = deque(maxlen=window)

    # ── control ───────────────────────────────────────────────────────────────

    def start(self) -> None:
        self._start_ts = time.monotonic()
        self._started_at = datetime.now()

    def tick(self) -> None:
        """Registra la finalización de un contrato."""
        self._done += 1
        self._ticks.append(time.monotonic())

    # ── métricas ──────────────────────────────────────────────────────────────

    @property
    def done(self) -> int:
        return self._done

    @property
    def pending(self) -> int:
        return max(0, self.total - self._done)

    @property
    def elapsed_seconds(self) -> float:
        if self._start_ts is None:
            return 0.0
        return time.monotonic() - self._start_ts

    @property
    def contracts_per_second(self) -> float:
        """Velocidad actual basada en la ventana deslizante."""
        if len(self._ticks) < 2:
            return 0.0
        span = self._ticks[-1] - self._ticks[0]
        if span <= 0:
            return 0.0
        return (len(self._ticks) - 1) / span

    @property
    def eta_seconds(self) -> Optional[float]:
        """Segundos estimados hasta completar. None si no hay datos suficientes."""
        speed = self.contracts_per_second
        if speed <= 0 or self.pending <= 0:
            return None
        return self.pending / speed

    # ── formateo ──────────────────────────────────────────────────────────────

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """Formatea segundos como 'Xh Ym Zs' o 'Ym Zs' o 'Zs'."""
        seconds = max(0, int(seconds))
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h > 0:
            return f"{h}h {m:02d}m {s:02d}s"
        if m > 0:
            return f"{m}m {s:02d}s"
        return f"{s}s"

    def started_at_str(self) -> str:
        if self._started_at is None:
            return '—'
        return self._started_at.strftime('%I:%M:%S %p  (%d/%m/%Y)')

    def eta_clock_str(self) -> str:
        """Hora estimada de finalización en formato explícito."""
        eta_s = self.eta_seconds
        if eta_s is None:
            return 'calculando...'
        finish = datetime.now() + timedelta(seconds=eta_s)
        # Si termina hoy, solo hora. Si es mañana, incluye la fecha.
        today = datetime.now().date()
        if finish.date() == today:
            return finish.strftime('%I:%M:%S %p')
        else:
            return finish.strftime('%I:%M:%S %p  del %d/%m/%Y')

    def eta_full_str(self) -> str:
        """Frase completa: duración restante + hora exacta de finalización."""
        eta_s = self.eta_seconds
        if eta_s is None:
            return 'calculando...'
        dur = self._format_duration(eta_s)
        clock = self.eta_clock_str()
        return f"{dur}  {SYM_ARROW}  termina a las {clock}"

    def eta_str(self) -> str:
        """Tiempo restante como duración legible."""
        eta_s = self.eta_seconds
        if eta_s is None:
            return 'calculando...'
        return self._format_duration(eta_s)

    def elapsed_str(self) -> str:
        return self._format_duration(self.elapsed_seconds)

    def speed_str(self) -> str:
        speed = self.contracts_per_second
        if speed <= 0:
            return '...'
        if speed >= 1:
            return f"{speed:.1f} contratos/s"
        secs_each = 1 / speed
        return f"~{secs_each:.0f}s/contrato"

    # ── panel visual ──────────────────────────────────────────────────────────

    def render_panel(self, estado: str = '', sede: str = '') -> str:
        """Devuelve un string multi-línea con el panel de progreso completo."""
        pct = 0 if self.total <= 0 else min(100, int(self.done * 100 / self.total))
        bar_width = 28
        filled = int(pct * bar_width / 100)
        bar = f"{GREEN}{'█' * filled}{RESET}{' ' * (bar_width - filled)}"

        eta_s  = self.eta_seconds
        if eta_s is None:
            eta_color = YELLOW
        elif eta_s < 300:
            eta_color = GREEN
        elif eta_s < 1800:
            eta_color = YELLOW
        else:
            eta_color = MAGENTA

        lines = [
            f"{CYAN}{'─' * 62}{RESET}",
            f"  ⏱️  Hora de inicio              : {BOLD}{self.started_at_str()}{RESET}",
            f"  📦 Progreso                    : {BOLD}{self.done}/{self.total}{RESET}  [{bar}] {BOLD}{pct}%{RESET}",
            f"  {SYM_SPEED} Velocidad actual             : {BOLD}{self.speed_str()}{RESET}",
            f"  {SYM_WAIT} Tiempo transcurrido          : {BOLD}{self.elapsed_str()}{RESET}",
            f"  {SYM_FLAG} Hora estimada de finalización: {eta_color}{BOLD}{self.eta_full_str()}{RESET}",
        ]
        if estado:
            lines.insert(1, f"  📋 Estado/Sede  : {BOLD}{estado}{RESET}"
                            + (f"  [{sede}]" if sede else ''))
        lines.append(f"{CYAN}{'─' * 62}{RESET}")
        return '\n'.join(lines)

    def print_panel(self, estado: str = '', sede: str = '') -> None:
        print(self.render_panel(estado, sede))
