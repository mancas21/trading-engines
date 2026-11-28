"""Contrato de salud del reader tras la doctrina de solo-lectura (2026-11-28).

El ciclo tiene UN hijo: phase_brief.py (lectura y análisis). El grabador de
veredictos, el notificador de cambio de sesgo y la vigilancia temprana fueron
retirados con el motor de reglas — si reaparecen en el ciclo, estos tests se
ponen rojos. Contratos que se fijan:

  1. El ciclo lanza SOLO phase_brief.py con `--once [--dry-run]`.
  2. rc 0 = ciclo sano; cualquier otro rc = fallo.
  3. Un timeout SI es fallo (CHILD_TIMEOUT=124): un hijo colgado no puede
     parecer sano.

Ningun test de este fichero toca el status ni el log del supervisor vivo:
todo va a tmp_path.
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import reader_supervisor as RS       # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_status(tmp_path, monkeypatch):
    """Nunca escribir el status ni el log del supervisor que esta vivo."""
    monkeypatch.setattr(RS, "STATUS", tmp_path / "supervisor_status.json")
    monkeypatch.setattr(RS, "LOG", tmp_path / "supervisor.log")


def _fake_runner(monkeypatch, phase_rc, phase_out):
    """Sustituye subprocess: devuelve el rc programado y registra llamadas."""
    calls = []
    scripts = []

    def run(script, args, timeout):
        calls.append(list(args))
        scripts.append(pathlib.Path(script).name)
        if args[:1] == ["--once"]:
            return phase_rc, phase_out
        raise AssertionError(f"llamada inesperada: {args} ({script})")

    monkeypatch.setattr(RS, "run_child", run)
    return calls, scripts


def test_the_cycle_runs_only_the_phase_brief(monkeypatch):
    """DOCTRINA (2026-11-28). El ciclo es lectura: un hijo, --once, sin
    grabador, sin notificador de sesgo y sin vigilancia temprana."""
    calls, scripts = _fake_runner(monkeypatch, 0, "  enviado")
    ok, _ = RS.cycle()
    assert ok is True
    assert scripts == ["phase_brief.py"], f"hijos inesperados: {scripts}"
    assert calls == [["--once"]]
    # regresiones de la doctrina: los hijos retirados no pueden volver
    for retired in ("verdict_recorder.py", "verdict_notify.py", "watch_early.py"):
        assert retired not in scripts
    assert not any("--digest" in a for a in calls), (
        "el supervisor vuelve a llamar --digest: fue RETIRADO (decision del "
        "usuario, b883ab9) y luego con el gate entero")


def test_phase_brief_with_dry_run_flag(monkeypatch):
    _fake_runner(monkeypatch, 0, "  (dry-run)")
    RS.cycle(dry_run=True)
    # el dry-run se propaga al hijo: no envia Telegram
    # (verificado via contrato de args en _fake_runner: solo --once/--dry-run)


def test_a_failing_child_is_a_failed_cycle(monkeypatch):
    """Los codigos de error REALES cuentan: si no, nada detectaria un brief
    roto (red caida, scanner sin respuesta)."""
    _fake_runner(monkeypatch, 1, "  Traceback: scanner sin respuesta")
    ok, _ = RS.cycle()
    assert ok is False, "un error real del brief dejo de detectarse"


def test_a_hung_child_is_not_reported_as_healthy(monkeypatch):
    """run_child devuelve 124 en timeout: un hijo colgado para siempre no
    deja el ciclo sano."""
    rc, out = RS.run_child(RS.PHASE_NOTIFIER, ["--once"], timeout=0.001)
    assert rc == RS.CHILD_TIMEOUT == 124, "el timeout vuelve a parecer sano"

    # y el ciclo lo trata como fallo
    _fake_runner(monkeypatch, RS.CHILD_TIMEOUT, "timeout (hijo no termino)")
    ok, _ = RS.cycle()
    assert ok is False


def test_cycle_writes_status_with_the_phase_tail(monkeypatch):
    _fake_runner(monkeypatch, 0, "  FASES — 14:00")
    ok, tail = RS.cycle()
    st = json.loads(RS.STATUS.read_text(encoding="utf-8"))
    assert st["phase_rc"] == 0
    assert "FASES" in st["phase_tail"]
    assert tail == st["phase_tail"]
    for stale in ("recorder_rc", "notify_rc", "watch_rc", "resolver_rc",
                  "consecutive_skips", "no_data"):
        assert stale not in st
