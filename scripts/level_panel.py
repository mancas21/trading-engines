#!/usr/bin/env python3
"""Mini-panel 15m/5m para acercarse a un nivel del plan (solo lectura).

Uso:
    python3 scripts/level_panel.py                # panel para JUPUSDT con niveles del plan
    python3 scripts/level_panel.py SOLUSDT 60.0 80.0

Imprime velas 15m y 5m recientes, RSI14, EMA20, VWAP por TF y la distancia
al nivel mas proximo. Marca CERCA cuando el precio esta dentro del umbral
(1.5% por defecto). Stdlib puro: corre con cualquier python3.

Convenciones del repo: horario Colombia (COT, UTC-5 fijo).
"""

import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

COT = timezone(timedelta(hours=-5))
FAPI = "https://fapi.binance.com"

# Niveles del plan de recuperacion 2026-12-06 (ver reader/monitor_15m.py)
PLAN = {
    "JUPUSDT": {
        "above": 0.2183,  # gatillo long: ruptura con OI creciendo
        "below": 0.1924,  # fallo del rebote: perdida de VWAP48/EMA20
    }
}
NEAR_PCT = 1.5  # % de distancia para considerar "cerca" del nivel


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "level-panel/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def rsi14(closes):
    d = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    g = [max(x, 0) for x in d]
    l = [max(-x, 0) for x in d]
    ag = sum(g[:14]) / 14
    al = sum(l[:14]) / 14
    for i in range(14, len(d)):
        ag = (ag * 13 + g[i]) / 14
        al = (al * 13 + l[i]) / 14
    return 100 - 100 / (1 + ag / al) if al > 0 else 100.0


def ema(vals, n):
    e = [vals[0]]
    k = 2 / (n + 1)
    for v in vals[1:]:
        e.append(v * k + e[-1] * (1 - k))
    return e[-1]


def panel(sym, levels):
    t = get(f"{FAPI}/fapi/v1/ticker/24hr?symbol={sym}")
    px = float(t["lastPrice"])
    print(f"\n=== {sym}  px={px}  hi24={t['highPrice']} lo24={t['lowPrice']} ===")

    # niveles y distancia
    nearest = None
    for kind, lvl in levels.items():
        d = (px / lvl - 1) * 100
        mark = "CERCA <<<<" if abs(d) <= NEAR_PCT else ""
        print(f"  nivel {kind}={lvl}: px {'+' if d >= 0 else ''}{d:.2f}% {mark}")
        if nearest is None or abs(d) < abs(nearest[1]):
            nearest = (kind, d)

    for tf, n in (("15m", 24), ("5m", 24)):
        k = get(f"{FAPI}/fapi/v1/klines?symbol={sym}&interval={tf}&limit={n + 30}")
        closes = [float(x[4]) for x in k]
        highs = [float(x[2]) for x in k]
        lows = [float(x[3]) for x in k]
        vols = [float(x[5]) for x in k]
        tp = [(highs[i] + lows[i] + closes[i]) / 3 for i in range(len(k))]
        vwap = sum(a * b for a, b in zip(tp[-48:], vols[-48:])) / sum(vols[-48:])
        r = rsi14(closes)
        e20 = ema(closes, 20)
        print(f"\n  -- {tf}: RSI14={r:.1f} EMA20={e20:.5g} VWAP48={vwap:.5g} --")
        print("     hora    cierre   max      min      vol")
        for x in k[-8:]:
            hh = datetime.fromtimestamp(x[0] / 1000, COT).strftime("%H:%M")
            print(f"     {hh}  {float(x[4]):.5g}  {float(x[2]):.5g}  {float(x[3]):.5g}  {float(x[5]):.3g}")
        # rango de las ultimas 3 velas vs nivel proximo
        hi3, lo3 = max(highs[-3:]), min(lows[-3:])
        print(f"     rango 3 velas: {lo3:.5g} - {hi3:.5g}")

    print(f"\n  nivel mas proximo: {nearest[0]} ({nearest[1]:+.2f}%)")
    print()


def main():
    sym = sys.argv[1] if len(sys.argv) > 1 else "JUPUSDT"
    levels = PLAN.get(sym, {})
    if len(sys.argv) >= 4:
        levels = {"above": float(sys.argv[2]), "below": float(sys.argv[3])}
    elif not levels:
        print(f"sin niveles de plan para {sym}; pasa niveles: {sys.argv[0]} {sym} ABOVE BELOW")
        return
    panel(sym, levels)


if __name__ == "__main__":
    main()
