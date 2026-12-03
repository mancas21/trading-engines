"""Capitulation gauge from funding/OI history — systematic, per symbol.

CHARTER: read-only ANALYSIS (PLAN.md). Pulls public fapi history (funding rate,
open interest, 24h ticker) and classifies each symbol with the same mechanical
criteria the episode study used by hand. Descriptive labels; no signal, no
orders, nothing sent anywhere.

Classification (thresholds are hypotheses, stated in the output):
  CAPITULACION (firma completa)    : funding at/below its own p10 AND OI 24h < -3%
                                     AND price 24h < -5%
  FUNDING EXTREMO, OI NO SANGRA    : funding at/below p10 but OI 24h >= -1%
                                     (floor premature — leverage not flushed)
  FUNDING EXTREMO, OI EN CONTRACCION: funding at/below p10 and OI 24h in [-3,-1)
  SIN FIRMA                        : otherwise

Usage: python scripts/capitulation_gauge.py [SYMBOL ...]   # default: bridge symbols
"""
from __future__ import annotations

import json
import statistics
import sys
import urllib.request

FAPI = "https://fapi.binance.com"
BRIDGE = "http://127.0.0.1:8000"


def _get(url: str, timeout: float = 15.0):
    req = urllib.request.Request(url, headers={"User-Agent": "capitulation-gauge/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:                                    # noqa: BLE001
        return None


def gauge(symbol: str) -> dict:
    fund_hist = _get(f"{FAPI}/fapi/v1/fundingRate?symbol={symbol}&limit=90") or []
    oi_hist = _get(f"{FAPI}/futures/data/openInterestHist?symbol={symbol}&period=1h&limit=48") or []
    tick = _get(f"{FAPI}/fapi/v1/ticker/24hr?symbol={symbol}") or {}

    rates = [float(f["fundingRate"]) for f in fund_hist]
    oi_series = [float(o["sumOpenInterestValue"]) for o in oi_hist]  # USD notional
    out = {
        "symbol": symbol,
        "n_funding": len(rates),
        "n_oi": len(oi_series),
        "funding_now": rates[-1] if rates else None,
        "funding_p10": statistics.quantiles(rates, n=10)[0] if len(rates) >= 10 else None,
        "funding_median": statistics.median(rates) if rates else None,
        "funding_24h_mean": statistics.fmean(rates[-3:]) if len(rates) >= 3 else None,
        "oi_24h_chg_pct": (100.0 * (oi_series[-1] / oi_series[-25] - 1.0))
                          if len(oi_series) >= 25 and oi_series[-25] else None,
        "oi_6h_chg_pct": (100.0 * (oi_series[-1] / oi_series[-7] - 1.0))
                         if len(oi_series) >= 7 and oi_series[-7] else None,
        "px_24h_chg_pct": float(tick["priceChangePercent"]) if tick else None,
    }
    label = "SIN FIRMA"
    # "extremo" = en/bajo su propio p10 Y al menos -1 bp por 8h (un historial
    # con funding microscópico, p. ej. XAU ≈ 0, no es señal de nada)
    if out["funding_now"] is not None and out["funding_p10"] is not None \
            and out["funding_now"] <= out["funding_p10"] \
            and out["funding_now"] <= -0.0001:
        oi24 = out["oi_24h_chg_pct"]
        px24 = out["px_24h_chg_pct"]
        if oi24 is not None and oi24 < -3.0 and px24 is not None and px24 < -5.0:
            label = "CAPITULACION (firma completa)"
        elif oi24 is not None and oi24 < -1.0:
            label = "FUNDING EXTREMO, OI EN CONTRACCION"
        else:
            label = "FUNDING EXTREMO, OI NO SANGRA (piso prematuro)"
    out["gauge"] = label
    return out


def main() -> int:
    args = [a.upper() for a in sys.argv[1:] if not a.startswith("-")]
    if args:
        symbols = args
    else:
        syms = _get(f"{BRIDGE}/symbols")
        symbols = syms.get("symbols") if isinstance(syms, dict) else None
        if not symbols:
            print("bridge :8000 no respondio /symbols; pasa simbolos como argumento")
            return 1
    print(f"{'symbol':<14} {'gauge':<38} {'fund now':>9} {'fund p10':>9} "
          f"{'OI 24h%':>8} {'OI 6h%':>8} {'px 24h%':>8}")
    for sym in symbols:
        g = gauge(sym)
        f = lambda v: f"{100 * v:+.4f}" if v is not None else "n/a"      # noqa: E731
        p = lambda v: f"{v:+.1f}" if v is not None else "n/a"            # noqa: E731
        print(f"{g['symbol']:<14} {g['gauge']:<38} {f(g['funding_now']):>9} "
              f"{f(g['funding_p10']):>9} {p(g['oi_24h_chg_pct']):>8} "
              f"{p(g['oi_6h_chg_pct']):>8} {p(g['px_24h_chg_pct']):>8}")
    print("\n(umbrales p10 / OI -3% / px -5% son hipotesis sin calibrar; "
          "etiqueta descriptiva, no senal)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
