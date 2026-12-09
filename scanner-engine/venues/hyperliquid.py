"""Hyperliquid adapter (public info API, POST, read-only).

Measured 2026-12-08 on JUP (sandbox probe, live):
  * POST /info {"type": "l2Book", "coin": "JUP"} -> levels[0]=bids,
    levels[1]=asks, each entry {px, sz, n}. The book arrives aggregated.
  * POST /info {"type": "recentTrades", "coin": "JUP"} -> list of
    {coin, side: 'B'|'A', px, sz, time (ms), tid}. side is the TAKER's
    direction: 'B' buy, 'A' sell. The feed is thin (10 trades spanned ~145s
    on JUP), so its flow contribution is small but real — window_cvd
    returns None when nothing lands in the window and the poller treats
    that exactly like kraken-JUP's missing flow.
  * POST /info {"type": "candleSnapshot", "req": {coin, interval,
    startTime}} -> candles {t: OPEN ms, T: CLOSE ms, o/h/l/c, v: base size,
    n: trades}. T makes closure EXPLICIT (T <= now), unlike Gate.

The POST body must be JSON; the transport here is local urllib with the
proxy bypassed, mirroring http_io.get() (see http_io.py WHY). OKX rejects
urllib's default UA — the same header treatment is applied here up front.
"""
from __future__ import annotations

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import outcomes as OUT  # noqa: E402  shared exit-bar selection (ceil semantics)
import pairs as P  # noqa: E402  the registry owns the venue symbols

import json
import time
import urllib.request

HL = "https://api.hyperliquid.xyz"
_UA = "Mozilla/5.0 (X11; Linux x86_64) trading-engines-scanner/1.0"


def _post(payload: dict, timeout: float = 15.0):
    req = urllib.request.Request(
        HL + "/info", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def symbol_for(pair: str) -> str:
    """Hyperliquid coin name from the registry. HL uses the bare base
    ('JUP', 'BTC'); raises when the registry says it is not listed."""
    try:
        s = P.venue_symbol(pair, "hyperliquid")
    except KeyError:
        s = None
    if not s:
        raise ValueError(f"hyperliquid: {pair} not listed in the registry")
    return s


def fetch_depth(pair: str):
    from types_ import Book

    book = _post({"type": "l2Book", "coin": symbol_for(pair)})
    levels = book.get("levels") or [[], []]
    bids = [(float(x["px"]), float(x["sz"])) for x in (levels[0] or [])][:20]
    asks = [(float(x["px"]), float(x["sz"])) for x in (levels[1] or [])][:20]
    if not bids or not asks:
        raise ValueError(f"hyperliquid one-sided book for {pair}")
    return Book(bid=bids[0][0], bids=bids, asks=asks)


def fetch_trades(pair: str, limit: int = 2000) -> list[dict]:
    out = []
    for t in _post({"type": "recentTrades", "coin": symbol_for(pair)}) or []:
        side = "buy" if t.get("side") == "B" else "sell"
        out.append({
            "ts": int(t["time"]) / 1000.0,
            "price": float(t["px"]),
            "size": float(t["sz"]),
            "taker_side": side,
        })
    return out


HL_BAR_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000, "30m": 1_800_000,
             "1H": 3_600_000, "4H": 14_400_000, "1D": 86_400_000}


def fetch_closed_bar(pair: str, bar: str = "1m", at_ms: int | None = None,
                     now_ms: int | None = None):
    if at_ms is None:
        at_ms = int(time.time() * 1000)
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    lookback = max(HL_BAR_MS.get(bar, 60_000) * 50, at_ms and 600_000 or 600_000)
    req = {"type": "candleSnapshot",
           "req": {"coin": symbol_for(pair), "interval": bar,
                   "startTime": int(now_ms - lookback)}}
    rows = _post(req) or []
    candidates = []
    for row in rows:
        close_ms = int(row["T"])          # HL states the close time explicitly
        if close_ms > now_ms:
            continue                       # still forming
        candidates.append((close_ms, {
            "open_ms": int(row["t"]), "close_ms": close_ms,
            "close": float(row["c"]), "volume": float(row["v"]),
        }))
    return OUT.select_exit_bar(candidates, at_ms, now_ms)
