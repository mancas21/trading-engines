"""Gate.io USDT-M futures adapter (v4, public, read-only).

Measured 2026-12-08 on JUP_USDT (sandbox probe, live):
  * contract JUP_USDT: quanto_multiplier = 1, order_size_min = 1 — price and
    size are per 1 JUP, so the default multipliers (1.0/1.0) are correct and
    the registry needs no price_mult/size_mult entry.
  * order_book limit accepts 5/10/20/50/100; entries carry {s: size, p: price}
    with bids descending and asks ascending.
  * trades carry a SIGNED `size`: positive = taker bought, negative = taker
    sold. The array is NEWEST-FIRST (create_time_ms descends) — window_cvd
    does not care about order, but keep the shape normalized anyway.
  * candlesticks carry {t: open unix SEC, v: contract volume, sum: quote
    turnover USD, o/h/l/c}. There is NO confirm flag: closure is inferred
    from t + bar length <= now, like the other inferring adapters.
"""
from __future__ import annotations

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import http_io  # noqa: E402  shared transport (bypasses the local TLS-breaking proxy)
import outcomes as OUT  # noqa: E402  shared exit-bar selection (ceil semantics)
import pairs as P  # noqa: E402  the registry owns the venue symbols

import json
import time
import urllib.request

GATE = "https://api.gateio.ws"


def _get(path: str, timeout: float = 15.0):
    return http_io.get(GATE + path, timeout=timeout)


def symbol_for(pair: str) -> str:
    """Gate contract name from the registry. Raises like kraken does when the
    registry says the venue does not list the pair — a fact, not a fault."""
    try:
        s = P.venue_symbol(pair, "gate")
    except KeyError:
        s = None
    if not s:
        raise ValueError(f"gate: {pair} not listed in the registry")
    return s


def parse_trades(raw: list) -> list[dict]:
    """Normalize /futures/usdt/trades to the common shape.

    size is SIGNED (positive = taker buy). A zero-size row carries no
    direction and cannot feed a CVD; it is skipped, not zeroed."""
    out = []
    for t in raw or []:
        sz = float(t.get("size") or 0)
        if sz == 0:
            continue
        # MEASURED 2026-12-08: Gate's `create_time_ms` is ALREADY unix seconds
        # with an ms fraction (1796777213.608 while now was 1796777327) — it
        # matches `create_time` exactly, so dividing by 1000 here would put
        # trades 3 decades in the past and window_cvd would never see them.
        ts = float(t.get("create_time") or t.get("create_time_ms") or 0)
        if ts > 1e12:                      # defensive: true-ms value from the API
            ts /= 1000.0
        out.append({
            "ts": ts,
            "price": float(t["price"]),
            "size": abs(sz),
            "taker_side": "buy" if sz > 0 else "sell",
        })
    return out


def fetch_depth(pair: str):
    from types_ import Book

    sym = symbol_for(pair)
    raw = _get(f"/api/v4/futures/usdt/order_book?contract={sym}&limit=20")
    bids = [(float(x["p"]), float(x["s"])) for x in raw.get("bids", [])]
    asks = [(float(x["p"]), float(x["s"])) for x in raw.get("asks", [])]
    if not bids or not asks:
        raise ValueError(f"gate one-sided book for {pair}")
    return Book(bid=bids[0][0], bids=bids, asks=asks)


def fetch_trades(pair: str, limit: int = 1000) -> list[dict]:
    """Newest-first page. 1000 is the API cap; on JUP 868 trades spanned
    ~29s (measured 2026-12-08), so the flow window is well covered."""
    sym = symbol_for(pair)
    raw = _get(f"/api/v4/futures/usdt/trades?contract={sym}&limit={limit}")
    return parse_trades(raw)


# Gate bar strings match ("1m"/"5m"); candle t is the OPEN unix second.
GATE_BAR_S = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800,
              "1h": 3600, "4h": 14400, "1d": 86400}


def fetch_candles(pair: str, bar: str = "1m", limit: int = 50) -> list[dict]:
    sym = symbol_for(pair)
    raw = _get(f"/api/v4/futures/usdt/candlesticks?contract={sym}&interval={bar}&limit={limit}")
    out = []
    for row in raw:
        # sum is quote turnover (USD); v is contract volume (quanto 1 -> JUP)
        vol = float(row.get("sum") or 0) or float(row.get("v") or 0)
        out.append({
            "ts_ms": int(row["t"]) * 1000,   # OPEN time
            "close": float(row["c"]),
            "volume": vol,
            "closed": None,                   # inferred in fetch_closed_bar
        })
    return out


def fetch_closed_bar(pair: str, bar: str = "1m", at_ms: int | None = None,
                     now_ms: int | None = None):
    if at_ms is None:
        at_ms = int(time.time() * 1000)
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    rows = fetch_candles(pair, bar=bar, limit=50)
    step_ms = GATE_BAR_S.get(bar, 60) * 1000
    candidates = []
    for row in rows:
        close_ms = int(row["ts_ms"]) + step_ms
        if close_ms > now_ms:            # still forming: never score against it
            continue
        candidates.append((close_ms, {
            "open_ms": int(row["ts_ms"]), "close_ms": close_ms,
            "close": row["close"], "volume": row["volume"],
        }))
    return OUT.select_exit_bar(candidates, at_ms, now_ms)


def fetch_open_interest(pair: str):
    sym = symbol_for(pair)
    raw = _get(f"/api/v4/futures/usdt/contracts/{sym}")
    return float(raw.get("open_interest_usd") or 0.0)
