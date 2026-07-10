"""Tests para worldclass_scraper.modules.progress — TimeEstimator."""
import time
import pytest
from worldclass_scraper.modules.progress import TimeEstimator


# ── helpers ───────────────────────────────────────────────────────────────────

def make_estimator(total: int = 100, window: int = 10) -> TimeEstimator:
    return TimeEstimator(total=total, window=window)


# ── init ──────────────────────────────────────────────────────────────────────

def test_initial_state():
    est = make_estimator(total=50)
    assert est.total == 50
    assert est.done == 0
    assert est.pending == 50
    assert est.elapsed_seconds == 0.0
    assert est.contracts_per_second == 0.0
    assert est.eta_seconds is None


# ── start ─────────────────────────────────────────────────────────────────────

def test_start_records_time():
    est = make_estimator()
    est.start()
    time.sleep(0.05)
    assert est.elapsed_seconds >= 0.04


def test_started_at_str_before_start():
    est = make_estimator()
    assert est.started_at_str() == '—'


def test_started_at_str_after_start():
    est = make_estimator()
    est.start()
    result = est.started_at_str()
    assert ':' in result  # formato HH:MM:SS


# ── tick ──────────────────────────────────────────────────────────────────────

def test_tick_increments_done():
    est = make_estimator(total=10)
    est.start()
    est.tick()
    est.tick()
    assert est.done == 2
    assert est.pending == 8


def test_pending_never_negative():
    est = make_estimator(total=2)
    est.start()
    for _ in range(5):
        est.tick()
    assert est.pending == 0


# ── velocidad ─────────────────────────────────────────────────────────────────

def test_speed_zero_with_single_tick():
    est = make_estimator()
    est.start()
    est.tick()
    # un solo tick no tiene span temporal → velocidad 0
    assert est.contracts_per_second == 0.0


def test_speed_positive_with_multiple_ticks():
    est = make_estimator(total=100, window=5)
    est.start()
    for _ in range(5):
        est.tick()
        time.sleep(0.01)
    assert est.contracts_per_second > 0


def test_speed_str_no_data():
    est = make_estimator()
    est.start()
    assert est.speed_str() == '...'


def test_speed_str_with_data():
    est = make_estimator(total=100, window=5)
    est.start()
    for _ in range(5):
        est.tick()
        time.sleep(0.01)
    result = est.speed_str()
    assert 'contrato' in result  # 'contratos/s' o 's/contrato'


# ── ETA ───────────────────────────────────────────────────────────────────────

def test_eta_none_without_speed():
    est = make_estimator()
    est.start()
    assert est.eta_seconds is None


def test_eta_none_when_complete():
    est = make_estimator(total=3)
    est.start()
    for _ in range(3):
        est.tick()
        time.sleep(0.01)
    # ya completado → pendiente=0
    assert est.eta_seconds is None


def test_eta_positive_with_speed():
    est = make_estimator(total=100, window=5)
    est.start()
    for _ in range(5):
        est.tick()
        time.sleep(0.01)
    eta = est.eta_seconds
    assert eta is not None
    assert eta > 0


def test_eta_str_no_data():
    est = make_estimator()
    est.start()
    assert est.eta_str() == 'calculando...'


def test_eta_str_with_data():
    est = make_estimator(total=100, window=5)
    est.start()
    for _ in range(5):
        est.tick()
        time.sleep(0.01)
    result = est.eta_str()
    assert result != '...'


def test_eta_clock_str_no_data():
    est = make_estimator()
    est.start()
    assert est.eta_clock_str() == 'calculando...'


def test_eta_clock_str_with_data():
    est = make_estimator(total=100, window=5)
    est.start()
    for _ in range(5):
        est.tick()
        time.sleep(0.01)
    result = est.eta_clock_str()
    # formato 12h con AM/PM
    assert ':' in result
    assert ('AM' in result or 'PM' in result)


# ── _format_duration ──────────────────────────────────────────────────────────

def test_format_duration_seconds_only():
    assert TimeEstimator._format_duration(45) == '45s'


def test_format_duration_minutes_and_seconds():
    assert TimeEstimator._format_duration(125) == '2m 05s'


def test_format_duration_hours():
    assert TimeEstimator._format_duration(3661) == '1h 01m 01s'


def test_format_duration_zero():
    assert TimeEstimator._format_duration(0) == '0s'


def test_format_duration_negative_clamps_to_zero():
    assert TimeEstimator._format_duration(-10) == '0s'


# ── render_panel ──────────────────────────────────────────────────────────────

def test_render_panel_contains_key_fields():
    est = make_estimator(total=50)
    est.start()
    panel = est.render_panel(estado='CASH', sede='WCG - GUAYAQUIL')
    assert 'CASH' in panel
    assert '0/50' in panel
    assert 'Hora de inicio' in panel
    assert 'finalización' in panel


def test_render_panel_shows_speed_after_ticks():
    est = make_estimator(total=50, window=5)
    est.start()
    for _ in range(5):
        est.tick()
        time.sleep(0.01)
    panel = est.render_panel()
    assert 'Velocidad' in panel


def test_elapsed_str_format():
    est = make_estimator()
    est.start()
    time.sleep(0.05)
    result = est.elapsed_str()
    assert 's' in result  # al menos segundos
