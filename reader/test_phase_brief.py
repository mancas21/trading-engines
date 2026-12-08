"""The automated hourly snapshot uses live quotes and scanner coverage, not candles."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import phase_brief as P  # noqa: E402


def test_sweep_does_not_fetch_binance_klines(monkeypatch):
    calls = []

    def fake_get(url, timeout=8.0, retries=1):
        calls.append(url)
        if url.endswith("/rank"):
            return {"rank": [{"pair": "BTC/USD", "n_venues": 3}]}
        if "/ticker/24hr?" in url:
            return {"lastPrice": "100", "highPrice": "110", "lowPrice": "90",
                    "priceChangePercent": "2.5"}
        if "/klines?" in url:
            return [[0, "0", "110", "90", "100", "1"] for _ in range(24)]
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr(P, "_get", fake_get)
    monkeypatch.setattr(P.time, "sleep", lambda seconds: None)

    rows = P.sweep()

    assert rows
    assert not any("/klines?" in url for url in calls)
    assert "hl" not in rows[0] and "lh" not in rows[0]
    assert "n_venues" in rows[0]


def test_dry_run_records_its_own_marker_so_the_loop_does_not_resweep(monkeypatch, tmp_path):
    state_file = tmp_path / "phase_state.json"
    monkeypatch.setattr(P, "STATE", state_file)
    sweeps = []
    monkeypatch.setattr(P, "sweep", lambda: sweeps.append(1) or [{"name": "BTC", "last": 1.0,
                                                                  "pos": 0.5, "chg": 0.0,
                                                                  "n_venues": 3}])
    assert P.do_once(dry=True) == 0
    assert P.do_once(dry=True) == 0  # second tick inside the hour: no new sweep
    assert len(sweeps) == 1
    assert P.load_state().get("last_dry")
    assert "last_sent" not in P.load_state()


def test_real_send_is_not_blocked_by_a_dry_run_marker(monkeypatch, tmp_path):
    state_file = tmp_path / "phase_state.json"
    state_file.write_text('{"last_dry": %f}' % __import__("time").time(), encoding="utf-8")
    monkeypatch.setattr(P, "STATE", state_file)
    assert P.should_send(force=False, dry=False) is True
    assert P.should_send(force=False, dry=True) is False


def test_cadence_is_one_hour_and_has_no_hidden_grace(monkeypatch, tmp_path):
    import time as _t
    state_file = tmp_path / "phase_state.json"
    monkeypatch.setattr(P, "STATE", state_file)
    state_file.write_text('{"last_sent": %f}' % (_t.time() - 1800), encoding="utf-8")
    assert P.should_send(force=False) is False   # 30 min: still quiet
    state_file.write_text('{"last_sent": %f}' % (_t.time() - 3700), encoding="utf-8")
    assert P.should_send(force=False) is True    # past one hour: due
