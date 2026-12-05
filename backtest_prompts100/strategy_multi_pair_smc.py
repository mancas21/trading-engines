"""Dos estrategias multi-par (6 perps) derivadas del analisis en vivo del chat:
divergencias, VWAP, ATR, CVD, funding y SMC (estructura, BOS, liquidity sweep).

Universo: BTCUSDT, ETHUSDT, SOLUSDT, HYPEUSDT, JUPUSDT, SUIUSDT (los mismos
perps de la criba de los 100 prompts). Timeframe 1h. Mismas convenciones del
sistema: senal en barra cerrada, fill en apertura siguiente, 1% de riesgo por
trade desde la distancia del stop, split 70/30 IS/OOS por barras.

Traduccion de los hallazgos del chat a proxies (OHLCV + funding real):
  CVD                 -> delta por barra CLV*volume, suma rolling 48 + z-score 96
  VWAP                -> roll_vwap 48 barras (2 dias en 1h)
  ATR                 -> ATR 14 (stops, trails y target)
  Divergencias        -> RSI-14 y CVD-z vs precio en ventana 24 barras:
                         precio hace LL y el oscilador no (alcista) y espejo
  SMC estructura      -> pivotes fractales 5-2-2 CONFIRMADOS con shift(2)
                         (sin lookahead), swing high/low vivo con edad <= 96h,
                         BOS = cruce del cierre sobre el swing vivo,
                         liquidity sweep = mea el swing y cierra de vuelta
  Funding             -> settlements reales de Binance, mediana rolling 3;
                         gates long f3 < 4e-5 y short f3 > -4e-5 (el pin
                         5e-5 visto en vivo vive en todos los perps)

903-9036 "Div-Pullback Regime" (reversion de pullback con divergencia):
  Divergencia RSI o CVD + tendencia (e20>e50 y cierre>e50 para longs) +
  pullback a la e20 + gate funding. Stop 2.5 ATR, trail chandelier 2.5 ATR,
  max 96h. El edge se concentra en SOL (net +17.8%, OOS PF 2.34), SUI
  (+7.5%, OOS PF 2.02) y HYPE (+2.8%, OOS PF 1.25); en BTC/ETH/JUP la
  senal es plana o negativa (documentado, no filtrado a mano).

904-9046 "Regime Engine Multi-pair" (tendencia con veto de divergencia):
  El motor campeon de JUP (901) generalizado: Donchian 30h O cruce EMA20/50
  en la ventana 14:00-17:59 UTC, gated por cierre>VWAP + CVD-z>0 + funding,
  mas VETO de divergencia contraria (no comprar con divergencia bajista
  activa, no vender con alcista). Cortos espejo con funding gate. Stop 3
  ATR, trail 3 ATR, max 240h. OOS positivo en los 6 pares:
  BTC +20.6% (PF 1.54) ETH +7.8 (1.19) SOL +16.6 (1.41)
  HYPE +5.9 (1.27) JUP +14.9 (1.31) SUI +1.5 (1.05). El PF completo pasa
  el gate 1.2 solo en ETH; la robustez aqui es el OOS consistente 6/6.

Descartado con evidencia (PF 0.7-0.9 en la mayoria de pares): reversiva
puramente SMC (sweep + divergencia contra VWAP/EMA50) y BOS sin cruce
(estado vs evento). El docstring del historial de decisiones vive en git.

Uso standalone:  python strategy_multi_pair_smc.py
Uso via run_all: MULTI_STRATS se puede extender en S.STRATS.

Datos: si falta el CSV 1h o el funding de un simbolo en ./data, se descargan
de la API publica de fapi (mismo patron que fetch_missing.py). El loader
instala un fallback ALT en btlib SOLO cuando el archivo original no existe,
asi el dataset de backtest-system queda intocado en la maquina local.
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
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "HYPEUSDT", "JUPUSDT", "SUIUSDT"]


# ------------------------------------------------------------------ datos
def _fetch_klines(symbol, interval, start_ms=1704067200000):
    rows, cur = [], start_ms
    while True:
        url = (f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}"
               f"&interval={interval}&startTime={cur}&limit=1500")
        with urllib.request.urlopen(url, timeout=20) as r:
            batch = json.loads(r.read())
        if not batch:
            break
        rows += batch
        cur = batch[-1][0] + 1
        if len(batch) < 1500:
            break
        time.sleep(0.12)
    cols = ["open_ts", "open", "high", "low", "close", "volume"]
    return pd.DataFrame([{c: r[i] for i, c in enumerate(cols)} for r in rows])


def _fetch_funding(symbol):
    url = f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={symbol}&limit=1000"
    with urllib.request.urlopen(url, timeout=20) as r:
        b = json.loads(r.read())
    return [{"t": x["fundingTime"], "r": float(x["fundingRate"])} for x in b]


def ensure_data(sym):
    DATA.mkdir(exist_ok=True)
    fp = DATA / f"{sym}_1h.csv"
    if not fp.exists():
        _fetch_klines(sym, "1h").to_csv(fp, index=False)
        print(f"{sym} 1h: descargado", flush=True)
    fp = DATA / f"{sym}_funding.json"
    if not fp.exists():
        fp.write_text(json.dumps(_fetch_funding(sym)))
        print(f"{sym} funding: descargado", flush=True)


_orig_src_files = B._src_files


def _src_files_with_alt(sym, tf):
    files = _orig_src_files(sym, tf)
    if not any(f.exists() for f in files):
        alt = DATA / f"{sym}_{tf}.csv"
        if alt.exists():
            return [alt]
    return files


B._src_files = _src_files_with_alt  # fallback: solo usa data/ si falta el original


# ------------------------------------------------------------------ features
def funding_gate(df, sym, side):
    """Funding real alineado a barra (mediana 3 settlements). Sin datos: True."""
    n = len(df)
    try:
        raw = json.loads((DATA / f"{sym}_funding.json").read_text())
        f = pd.Series({int(x["t"]): float(x["r"]) for x in raw}).sort_index()
        f3 = f.rolling(3, min_periods=1).median()
        frm = pd.DataFrame({"ts": f3.index.values.astype("int64"), "v": f3.values})
        al = pd.merge_asof(
            pd.DataFrame({"ts": df["open_ts"].values.astype("int64")}), frm,
            on="ts", direction="backward")
        v = al["v"].values
        m = (v < 4e-5) if side == "long" else (v > -4e-5)
        return np.where(np.isnan(v), True, m).astype(bool)
    except Exception:
        return np.ones(n, bool)


def cross_up(a, b):
    return ((a > b) & (a.shift(1) <= b.shift(1))).values


def cross_dn(a, b):
    return ((a < b) & (a.shift(1) >= b.shift(1))).values


def smc_features(df):
    c, h, l, v = df["close"], df["high"], df["low"], df["volume"]
    n = len(df)
    a = B.atr(df, 14)
    vwap = B.roll_vwap(df, 48)
    rng = (h - l).replace(0, np.nan)
    clv = ((c - l) - (h - c)) / rng
    cvd_z = B.zscore((clv * v).rolling(48).sum(), 96)
    r = B.rsi(c, 14)
    e20, e50 = B.ema(c, 20), B.ema(c, 50)

    ph = h.rolling(5, center=True).max() == h
    pl = l.rolling(5, center=True).min() == l
    ph_conf = ph.shift(2).fillna(False)
    pl_conf = pl.shift(2).fillna(False)
    idx = pd.Series(np.arange(n), index=df.index)
    age_sh = idx.where(ph_conf).ffill()
    age_sl = idx.where(pl_conf).ffill()
    fresh_sh = ((np.arange(n) - age_sh) <= 96).values
    fresh_sl = ((np.arange(n) - age_sl) <= 96).values
    sh = pd.Series(np.where(ph_conf, h, np.nan), index=df.index).ffill().shift(1)
    sl = pd.Series(np.where(pl_conf, l, np.nan), index=df.index).ffill().shift(1)

    return dict(c=c, h=h, l=l, n=n, a=a, vwap=vwap, cvd_z=cvd_z, r=r,
                e20=e20, e50=e50, sh=sh, sl=sl,
                bos_up=cross_up(c, sh) & fresh_sh,
                bos_dn=cross_dn(c, sl) & fresh_sl,
                sweep_lo=((l < sl) & (c > sl) & fresh_sl).values,
                sweep_hi=((h > sh) & (c < sh) & fresh_sh).values)


def rsi_div(h, l, r, look=24):
    bull = ((l < l.rolling(look).min().shift(1))
            & (r > r.rolling(look).min().shift(1))).values
    bear = ((h > h.rolling(look).max().shift(1))
            & (r < r.rolling(look).max().shift(1))).values
    return bull, bear


def cvd_div(h, l, cvd_z, look=24):
    bull = ((l < l.rolling(look).min().shift(1))
            & (cvd_z > cvd_z.rolling(look).min().shift(1))).values
    bear = ((h > h.rolling(look).max().shift(1))
            & (cvd_z < cvd_z.rolling(look).max().shift(1))).values
    return bull, bear


def mk(df, le, se, sd, trail=None, tgt=None, mb=96):
    a = B.atr(df, 14)
    n = len(df)
    d = dict(long_entry=np.asarray(le, bool), short_entry=np.asarray(se, bool),
             long_exit=np.zeros(n, bool), short_exit=np.zeros(n, bool),
             stop_dist=(sd * a).values, max_bars=np.full(n, mb))
    if trail:
        d["trail_dist"] = (trail * a).values
    if tgt:
        d["target_dist"] = (tgt * a).values
    return d


# ------------------------------------------------------------------ senales
def div_pullback_sig(df, sym):
    f = smc_features(df)
    rb, rr = rsi_div(f["h"], f["l"], f["r"])
    cb, cr = cvd_div(f["h"], f["l"], f["cvd_z"])
    c = f["c"]
    fl = funding_gate(df, sym, "long")
    fsh = funding_gate(df, sym, "short")
    upt = ((f["e20"] > f["e50"]) & (c > f["e50"])).values
    dnt = ((f["e20"] < f["e50"]) & (c < f["e50"])).values
    pull_lo = ((c < f["e20"]) | (f["l"] <= f["e20"])).values
    pull_hi = ((c > f["e20"]) | (f["h"] >= f["e20"])).values
    le = (rb | cb) & upt & pull_lo & fl
    se = (rr | cr) & dnt & pull_hi & fsh
    return mk(df, le, se, sd=2.5, trail=2.5, mb=96)


def regime_engine_sig(df, sym):
    f = smc_features(df)
    rb, rr = rsi_div(f["h"], f["l"], f["r"])
    cb, cr = cvd_div(f["h"], f["l"], f["cvd_z"])
    c = f["c"]
    n = len(df)
    fl = funding_gate(df, sym, "long")
    fsh = funding_gate(df, sym, "short")
    ts = pd.to_datetime(df["open_ts"], unit="ms", utc=True)
    win = ts.dt.hour.isin([14, 15, 16, 17]).values
    base = ((c > f["vwap"]) & (f["cvd_z"] > 0) & fl).values
    base_s = ((c < f["vwap"]) & (f["cvd_z"] < 0) & fsh).values
    donch = (c > f["h"].rolling(30).max().shift(1)).values
    donch_s = (c < f["l"].rolling(30).min().shift(1)).values
    ema_x = ((f["e20"] > f["e50"]) & (f["e20"].shift(1) <= f["e50"].shift(1))).values & win
    ema_xs = ((f["e20"] < f["e50"]) & (f["e20"].shift(1) >= f["e50"].shift(1))).values & win
    le = (donch | ema_x) & base & ~cr
    se = (donch_s | ema_xs) & base_s & ~rb
    return mk(df, le, se, sd=3, trail=3, mb=240)


# ------------------------------------------------------------------ registro
MULTI_STRATS = []
for _i, _sym in enumerate(SYMBOLS):
    MULTI_STRATS.append(dict(no=9031 + _i, name=f"Div-Pullback {_sym}", sym=_sym,
                             tf="1h", group="smc_div",
                             build=lambda df, s=_sym: div_pullback_sig(df, s),
                             notes="div RSI|CVD + pullback e20 en tendencia + "
                                   "gate funding; stop 2.5 ATR, trail 2.5, 96h"))
    MULTI_STRATS.append(dict(no=9041 + _i, name=f"Regime Engine {_sym}", sym=_sym,
                             tf="1h", group="smc_regime",
                             build=lambda df, s=_sym: regime_engine_sig(df, s),
                             notes="donch30|ema-cross 14-17UTC + VWAP+CVD+funding "
                                   "+ veto divergencia; stop 3 ATR, trail 3, 240h"))


def _report(rows):
    for r in rows:
        if r.get("error"):
            print(f"[{r.get('no', '?'):4}] ERROR: {r['error']}")
            continue
        print(f"[{r['no']:4}] {r['name']:26s} {r['tf']:3s} "
              f"cost={int(r['cost_bps'] * 1e4):2d}bp net={r['net'] * 100:7.1f}% "
              f"dd={r['mdd'] * 100:6.1f}% pf={r['pf']:5.2f} n={r['n']:4d} | "
              f"OOS net={r['oos_net'] * 100:7.1f}% pf={r['oos_pf']:5.2f} "
              f"n={r['oos_n']:4d} "
              f"{'GATE' if r['gate'] else ''}{' OOS_OK' if r['oos_ok'] else ''}")


def main():
    import run_all

    for st in MULTI_STRATS:
        ensure_data(st["sym"])
        rows = run_all.run_one(st, [0.0011, 0.0022])
        for r in rows:
            r["no"] = st["no"]
            r.pop("eq", None)
        _report(rows)


if __name__ == "__main__":
    main()
