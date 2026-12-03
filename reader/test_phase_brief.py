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
