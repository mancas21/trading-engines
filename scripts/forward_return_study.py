"""Event study: conditional forward returns of ledger events, with block-bootstrap CIs.

CHARTER: read-only ANALYSIS (PLAN.md §1/§4). Reads data/snapshots.db (measurements)
and Binance fapi 1h klines (historical analysis may read candles). Computes no
signal, sends nothing, writes nothing back to the ledger.

Method
------
For every ledger snapshot, define mechanical event flags (thresholds are
hypotheses to calibrate, not conclusions):
  absorption_bid : tape buy-dominant (buy% >= 52) while book is ask-stacked (imb <= -20)
  absorption_ask : tape sell-dominant (buy% <= 48) while book is bid-stacked (imb >= +20)
  funding_extreme: |funding_8h| >= 3 bp
  venue_skew     : cross-venue flow median deviates >= 8 pp from 0.5

Forward returns are labeled from 1h klines closes at horizons 1h/4h/24h.
Only snapshots old enough to have a completed horizon are labeled for it.

Inference: moving-block bootstrap over the event time series (block = 3 events,
2000 resamples) -> 90% percentile CI of the mean. Excess = event mean minus the
symbol's unconditional mean at the same horizon. With small n the CIs are wide
by construction — that is the honest result, not a bug. The header reports how
many event definitions were tested (multiple-testing surface).

Usage: python scripts/forward_return_study.py [--db data/snapshots.db]
"""
from __future__ import annotations

import json
import random
import sqlite3
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_DB = ROOT / "data" / "snapshots.db"
FAPI = "https://fapi.binance.com"
HORIZONS = {"1h": 1, "4h": 4, "24h": 24}
BLOCK = 3
ITERS = 2000
RNG_SEED = 20261202

EVENTS = {
    "absorption_bid": lambda r: (r["tape_buy_pct"] is not None and r["tape_buy_pct"] >= 52.0
                                 and r["dom_imbalance_pct"] is not None and r["dom_imbalance_pct"] <= -20.0),
    "absorption_ask": lambda r: (r["tape_buy_pct"] is not None and r["tape_buy_pct"] <= 48.0
                                 and r["dom_imbalance_pct"] is not None and r["dom_imbalance_pct"] >= 20.0),
    "funding_extreme": lambda r: (r["funding_8h"] is not None and abs(r["funding_8h"]) >= 0.0003),
    "venue_skew": lambda r: (r["flow_median"] is not None and abs(r["flow_median"] - 0.5) >= 0.08),
}


def load_snapshots(db_path: Path) -> list[dict]:
    con = sqlite3.connect(db_path)
    try:
        rows = con.execute(
            "SELECT s.symbol, s.ts, s.tape_buy_pct, s.dom_imbalance_pct, s.funding_8h, s.flow_median, "
            "       s.oi_usd, c.sources_json "
            "FROM snapshots s JOIN cycles c ON c.cycle_id = s.cycle_id ORDER BY s.ts").fetchall()
    finally:
        con.close()
    out = []
    for sym, ts, buy, imb, fund, flow, oi, src in rows:
        out.append({"symbol": sym, "ts": ts, "tape_buy_pct": buy, "dom_imbalance_pct": imb,
                    "funding_8h": fund, "flow_median": flow, "oi_usd": oi})
    return out


def fetch_klines(symbol: str) -> list[tuple[float, float]]:
    """1h klines (open_time_ms, close), newest ~500h."""
    url = f"{FAPI}/fapi/v1/klines?symbol={symbol}&interval=1h&limit=500"
    req = urllib.request.Request(url, headers={"User-Agent": "forward-return-study/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = json.loads(r.read())
    return [(float(k[0]) / 1000.0, float(k[4])) for k in raw]


def fwd_return(klines: list[tuple[float, float]], ts: float, horizon_h: int) -> float | None:
    """Return close(t+horizon)/close(first close after ts) - 1; None if horizon incomplete."""
    # base: close of the first hourly bar whose close is at/after ts
    base = None
    for t, c in klines:
        if t + 3600.0 > ts:               # first bar whose close is at/after ts
            base = c
            break
    if base is None:
        return None
    target_t = ts + horizon_h * 3600.0
    fwd = None
    for t, c in klines:
        if t + 3600.0 >= target_t:
            fwd = c
            break
    if fwd is None or base in (0, None):
        return None
    return fwd / base - 1.0


def block_bootstrap_ci(xs: list[float], block: int = BLOCK, iters: int = ITERS,
                       seed: int = RNG_SEED) -> tuple[float, float] | None:
    """90% percentile CI of the mean via moving-block bootstrap. None if too few points."""
    n = len(xs)
    if n < 3:
        return None
    rng = random.Random(seed)
    means = []
    n_blocks = max(1, -(-n // block))
    for _ in range(iters):
        sample = []
        while len(sample) < n:
            start = rng.randrange(max(1, n - block + 1))
            sample.extend(xs[start:start + block])
        means.append(statistics.fmean(sample[:n]))
    means.sort()
    lo = means[int(0.05 * iters)]
    hi = means[min(iters - 1, int(0.95 * iters))]
    return lo, hi


def fmt(x: float | None, pct=True) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:+.2f}%" if pct else f"{x:g}"


def main() -> int:
    db_path = Path(sys.argv[sys.argv.index("--db") + 1]) if "--db" in sys.argv else DEFAULT_DB
    snaps = load_snapshots(db_path)
    if not snaps:
        print("ledger vacío; graba ciclos con snapshot_ledger.py record primero")
        return 1

    symbols = sorted({s["symbol"] for s in snaps})
    klines: dict[str, list] = {}
    failed = []
    for sym in symbols:
        try:
            klines[sym] = fetch_klines(sym)
        except Exception:                               # noqa: BLE001
            failed.append(sym)
    if failed:
        print(f"klines no disponibles para: {', '.join(failed)} (declarado ausente, no imputado)")

    # unconditional baselines per symbol/horizon (only snapshots old enough)
    baseline: dict[tuple[str, str], list[float]] = {}
    for s in snaps:
        sym = s["symbol"]
        if sym not in klines:
            continue
        for hname, h in HORIZONS.items():
            r = fwd_return(klines[sym], s["ts"], h)
            if r is not None:
                baseline.setdefault((sym, hname), []).append(r)

    # events
    events: dict[str, list[dict]] = {name: [] for name in EVENTS}
    for s in snaps:
        if s["symbol"] not in klines:
            continue
        for name, flag in EVENTS.items():
            if flag(s):
                events[name].append(s)

    n_tests = len(EVENTS) * len(HORIZONS)
    now = time.time()
    print(f"ledger: {len(snaps)} snapshots, {len(symbols)} símbolos, "
          f"{snaps[0]['ts']:.0f} → {snaps[-1]['ts']:.0f}  | superficie de tests: {n_tests}")
    for name, evs in events.items():
        print(f"\n== {name} — n={len(evs)} ==")
        for hname, h in HORIZONS.items():
            xs, excess = [], []
            for e in evs:
                age_h = (now - e["ts"]) / 3600.0
                if age_h < h:                     # horizon not complete yet
                    continue
                r = fwd_return(klines[e["symbol"]], e["ts"], h)
                if r is None:
                    continue
                xs.append(r)
                bl = baseline.get((e["symbol"], hname))
                if bl:
                    excess.append(r - statistics.fmean(bl))
            if not xs:
                print(f"  {hname:>3}: sin observaciones completas aún")
                continue
            ci = block_bootstrap_ci(xs)
            ci_s = f"  CI90 [{fmt(ci[0])}, {fmt(ci[1])}]" if ci else "  CI90 n/a (n<3)"
            hit = 100.0 * sum(1 for x in xs if x > 0) / len(xs)
            print(f"  {hname:>3}: n={len(xs):>3}  media {fmt(statistics.fmean(xs))}  "
                  f"mediana {fmt(statistics.median(xs))}  hit {hit:.0f}%  "
                  f"exceso vs base {fmt(statistics.fmean(excess)) if excess else 'n/a'}{ci_s}")
    print("\n(n pequeño ⇒ CIs anchos; umbrales son hipótesis sin calibrar; "
          "medición, no señal)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
