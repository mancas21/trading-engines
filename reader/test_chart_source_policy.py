"""The CLI snapshot must not reconstruct chart structure from Binance candles.

TakeProfit is the only chart source; this CLI reports non-chart live feeds only.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scanner-engine"))

import live_reader as L  # noqa: E402


class _Response:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        bar = [0, "0", "1.5", "1.0", "1.25", "10"]
        return json.dumps([bar] * 300).encode()


def test_snapshot_excludes_binance_klines_and_declares_takeprofit_chart_source(monkeypatch):
    monkeypatch.setattr(L, "src_binance", lambda symbol: {"ok": True})
    monkeypatch.setattr(L, "src_scanner", lambda symbol: {"ok": True})
    monkeypatch.setattr(L, "src_prices_24h", lambda symbol=None: {"ok": True})
    monkeypatch.setattr(L, "src_macro", lambda: {"ok": True})

    candle_requests = []

    def observe_urlopen(request, *args, **kwargs):
        url = getattr(request, "full_url", str(request))
        if "/klines" in url:
            candle_requests.append(url)
        return _Response()

    monkeypatch.setattr(L.urllib.request, "urlopen", observe_urlopen)
    result = L.read_all("BTCUSDT")

    assert "structure" not in result["sources"]
    assert result["chart_source"] == "TakeProfit"
    assert result["chart_data_included"] is False
    assert candle_requests == []
    assert set(result["sources"]) == {"binance", "scanner", "prices_24h", "macro"}
