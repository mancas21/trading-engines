"""El precio 24h debe describir el activo ANALIZADO o declararse ausente."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scanner-engine"))

import live_reader as L  # noqa: E402


class _Resp:
    def __init__(self, payload):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        import json
        return json.dumps(self._payload).encode()


def _stub_dom(monkeypatch):
    monkeypatch.setattr(L, "_json", lambda url, timeout=20.0: {"dom": {}, "source": "binance_futures"})


def test_unmapped_symbol_is_not_reported_ok_on_bitcoin_alone(monkeypatch):
    _stub_dom(monkeypatch)
    monkeypatch.setattr(L.urllib.request, "urlopen",
                        lambda url, timeout=20: _Resp({"bitcoin": {"usd": 1}}))
    out = L.src_prices_24h(symbol="NVDAUSDT")
    assert out["ok"] is False
    assert "sin id de CoinGecko" in out["error"]


def test_mapped_symbol_missing_from_response_is_not_ok(monkeypatch):
    _stub_dom(monkeypatch)
    monkeypatch.setattr(L.urllib.request, "urlopen",
                        lambda url, timeout=20: _Resp({"bitcoin": {"usd": 1}}))
    out = L.src_prices_24h(symbol="SUIUSDT")
    assert out["ok"] is False
    assert "sui" in out["error"]


def test_mapped_symbol_present_is_ok(monkeypatch):
    _stub_dom(monkeypatch)
    monkeypatch.setattr(L.urllib.request, "urlopen",
                        lambda url, timeout=20: _Resp({"bitcoin": {"usd": 1},
                                                       "hyperliquid": {"usd": 2}}))
    out = L.src_prices_24h(symbol="HYPEUSDT")
    assert out["ok"] is True
    assert out["cg_id"] == "hyperliquid"
