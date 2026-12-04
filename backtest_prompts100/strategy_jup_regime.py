"""Estrategia JUP regime engine, derivada del analisis en vivo del chat.

Origen: sesiones de monitorizacion JUPUSDT 15m/1h (scanner, OI, funding, CVD,
VWAP, takeprofit estructura). Los hallazgos de ese analisis se traducen a
proxies calculables sobre OHLCV + funding real, porque el backtest system
historico solo conserva klines y funding settlements (no OI ni CVD por barra):

  Hallazgo en vivo              -> proxy en backtest
  -------------------------        --------------------------------------
  CVD                             -> delta por barra CLV*volume (close
                                     location value pesada por volumen),
                                     suma rolling 96 y z-score 96
  VWAP como eje del regime        -> roll_vwap 48 barras (2 dias en 1h)
  Funding pin 3.2e-5 <-> 5e-5     -> settlements reales de Binance (JUP
  (anomalia vista en vivo)           paga cada 4h), mediana rolling 3 para
                                     robustecer; gate long f3 < 4e-5
  OI subiendo + precio arriba     -> solo se aceptan rupturas con flujo
  (largos nuevos, no cobertura)      CVD positivo (cvd_z > 0) y precio
                                     sobre VWAP: breakout con OI nueva
  Sesion EU/US 14:00-17:59 UTC    -> ventana horaria de #71 (unica
                                     combinacion JUP que paso gate completo)

Resultado del proceso de seleccion (JUPUSDT 1h, split 70/30, 11/22 bps):
- REVERSIVA A LA MEDIA (capitulacion, squeeze fade, short attack sobre
  proxies): PF 0.80-0.92 en todos los componentes -> DESCARTADA. La historia
  de JUP (bh -67.6%) castiga comprar caidas y el fade de extensión pierde OOS.
- SHORTS por ruptura a la baja: PF 1.08 full pero PF 0.85 OOS -> DESCARTADOS.
  El motor queda long-only; el sesgo short del analisis en vivo era de
  contexto puntual, no de regimen historico.
- CAMPEON: Donchian breakout (close > hh_n.shift(1)) O EMA20/50 cross en la
  ventana horaria, ambos gated por close > VWAP, cvd_z > 0 y funding
  mediana-3 < 4e-5; stop inicial 3 ATR, trail chandelier 3 ATR.
  - 901 (hh_n=30):  net +14.7%  PF 1.25  n=152 | OOS +22.3%  PF 2.20  n=49
                    a 22 bps:   net +10.5%  PF 1.18        OOS PF 2.08
  - 902 (hh_n=96):  net +26.2%  PF 1.87  n=79  | OOS +22.4%  PF 3.59  n=30
                    a 22 bps:   net +23.7%  PF 1.77        OOS PF 3.39
    menos trades (n OOS en el limite del gate): mayor concentracion.
  (cvd_z usa z-score de ventana 96; el CVD suma rolling 96 barras = 4 dias)

Convenciones del sistema: senal en barra cerrada, fill en apertura siguiente,
stop gana empates, 1% de riesgo por trade desde la distancia del stop, split
70/30 IS/OOS por barras. Funding se usa como GATE de senal; para devengarlo
en el PnL del motor, cambiar el group a "funding" (run_all pasa entonces
B.funding_series; requiere binance_funding/JUPUSDT_funding.json en SRC).

Uso standalone:  python strategy_jup_regime.py
Uso via run_all: JUP_STRATS se puede extender en S.STRATS.

Datos: si no existen en ./data, se descargan de la API publica de fapi
(klines 1h/15m y funding history), mismo patron que fetch_missing.py.
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

import btlib as B

WORK = Path(__file__).parent
DATA = WORK / "data"
START_MS = 1704067200000  # 2024-01-01 (listing del perp)


def _fetch_klines(symbol, interval, start_ms):
    rows, cur = [], start_ms
    while True:
        url = (f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}"
               f"&interval={interval}&startTime={cur}&limit=1500")
        with urllib.request.urlopen(url, timeout=15) as r:
            batch = json.loads(r.read())
        if not batch:
            break
        rows += batch
        cur = batch[-1][0] + 1
        if len(batch) < 1500:
            break
        time.sleep(0.15)
    cols = ["open_ts", "open", "high", "low", "close", "volume"]
    return pd.DataFrame([{c: r[i] for i, c in enumerate(cols[:6])} for r in rows])


def _fetch_funding(start_ms):
    rows, cur = [], start_ms
    while True:
        url = (f"https://fapi.binance.com/fapi/v1/fundingRate?symbol=JUPUSDT"
               f"&startTime={cur}&limit=1000")
        with urllib.request.urlopen(url, timeout=15) as r:
            b = json.loads(r.read())
        if not b:
            break
        rows += [{"t": x["fundingTime"], "r": float(x["fundingRate"])} for x in b]
        cur = b[-1]["fundingTime"] + 1
        if len(b) < 1000:
            break
        time.sleep(0.15)
    return rows


def ensure_data():
    DATA.mkdir(exist_ok=True)
    for tf in ("1h", "15m"):
        fp = DATA / f"JUPUSDT_{tf}.csv"
        if not fp.exists():
            _fetch_klines("JUPUSDT", tf, START_MS).to_csv(fp, index=False)
            print(f"JUPUSDT {tf}: descargado a {fp.name}", flush=True)
    fp = DATA / "JUPUSDT_funding.json"
    if not fp.exists():
        fp.write_text(json.dumps(_fetch_funding(START_MS)))
        print(f"JUPUSDT funding: descargado a {fp.name}", flush=True)


def funding_gates(df):
    """Funding real alineado a cada barra (solo settlements ya conocidos).

    Mediana de los ultimos 3 settlements (JUP paga cada 4h) para robustecer
    frente al pin 5e-5 y spikes. Sin archivo de funding (o sin red): gates
    en True con aviso. Solo se usa el gate long (el motor es long-only).
    """
    n = len(df)
    ok_long = np.ones(n, bool)
    fp = DATA / "JUPUSDT_funding.json"
    try:
        if not fp.exists():
            fp.write_text(json.dumps(_fetch_funding(START_MS)))
        raw = json.loads(fp.read_text())
        f = pd.Series({int(x["t"]): float(x["r"]) for x in raw}).sort_index()
        f3 = f.rolling(3, min_periods=1).median()
        frm = pd.DataFrame({"ts": f3.index.values.astype("int64"),
                            "v": f3.values})
        al = pd.merge_asof(
            pd.DataFrame({"ts": df["open_ts"].values.astype("int64")}), frm,
            on="ts", direction="backward")
        v = al["v"].values
        ok_long = np.where(np.isnan(v), True, v < 4e-5)
    except Exception as e:
        print(f"funding gate OFF ({type(e).__name__}: {e})", flush=True)
    return np.asarray(ok_long, bool)


def jup_regime_sig(df, hh_n=30):
    """Motor long-only: breakout Donchian O cross EMA en sesion, gated."""
    c, h, v = df["close"], df["high"], df["volume"]
    n = len(df)

    a = B.atr(df, 14)
    vwap = B.roll_vwap(df, 48)
    rng = (df["high"] - df["low"]).replace(0, np.nan)
    clv = ((c - df["low"]) - (df["high"] - c)) / rng
    cvd_z = B.zscore((clv * v).rolling(96).sum(), 96)
    f_long = funding_gates(df)

    e20, e50 = B.ema(c, 20), B.ema(c, 50)
    ts = pd.to_datetime(df["open_ts"], unit="ms", utc=True)
    win = ts.dt.hour.isin([14, 15, 16, 17]).values

    base = ((c > vwap) & (cvd_z > 0) & f_long & (a > 0)).values
    donch = ((c > h.rolling(hh_n).max().shift(1)) & base).values
    ema = ((e20 > e50) & (e20.shift(1) <= e50.shift(1)) & base & win)

    return dict(long_entry=donch | ema.values,
                short_entry=np.zeros(n, bool),
                long_exit=np.zeros(n, bool),
                short_exit=np.zeros(n, bool),
                stop_dist=(3.0 * a).values,
                trail_dist=(3.0 * a).values)


JUP_STRATS = [
    dict(no=901, name="JUP regime engine", sym="JUPUSDT", tf="1h",
         group="jup_regime", build=lambda df: jup_regime_sig(df, hh_n=30),
         notes="long Donchian 30h o EMA20/50 en 14-17 UTC, gated VWAP 48 + "
               "CVD z96 + funding mediana3<4e-5, stop 3 ATR, trail 3 ATR"),
    dict(no=902, name="JUP regime engine slow", sym="JUPUSDT", tf="1h",
         group="jup_regime", build=lambda df: jup_regime_sig(df, hh_n=96),
         notes="mismo motor con Donchian 96h: menos trades, mayor PF"),
]


def _report(rows):
    for r in rows:
        if r.get("error"):
            print(f"[{r['no']:3d}] ERROR: {r['error']}")
            continue
        print(f"[{r['no']:3d}] {r['name']:22s} {r['sym']:8s} {r['tf']:3s} "
              f"cost={int(r['cost_bps'] * 1e4):2d}bp net={r['net'] * 100:7.1f}% "
              f"dd={r['mdd'] * 100:6.1f}% pf={r['pf']:5.2f} n={r['n']:4d} "
              f"wr={r['wr'] * 100:4.1f}% | OOS net={r['oos_net'] * 100:7.1f}% "
              f"pf={r['oos_pf']:5.2f} n={r['oos_n']:4d} "
              f"{'GATE' if r['gate'] else ''}{' OOS_OK' if r['oos_ok'] else ''}")


def main():
    import run_all

    ensure_data()
    for st in JUP_STRATS:
        rows = run_all.run_one(st, [0.0011, 0.0022])
        for r in rows:
            r["no"] = st["no"]
            r.pop("eq", None)
        _report(rows)


if __name__ == "__main__":
    main()
