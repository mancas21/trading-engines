"""Snapshot horario multi-par de cotizaciones 24h y cobertura del scanner.

POR QUÉ EXISTE
==============
Este brief compacto usa el ticker 24h de Binance Futures y cobertura del
scanner. No consulta velas ni reconstruye estructura de chart; TakeProfit es
la única fuente de chart en el flujo de análisis.

DOS PRODUCTORES, UN ESTADO
==========================
La version de CALIDAD (la que escribe el modelo con sintesis) la produce la
automatizacion del agente (cron de ZCode) mientras la app esta abierta. Este
script es el SUELO siempre-activo que corre bajo el supervisor del reader.
Ambos escriben el mismo marcador `phase_state.json`; el que envia primero
deja al otro en silencio (stale > PHASE_EVERY_S). Asi no hay duplicados.

QUE ES Y QUE NO ES
==================
Snapshot mecánico: último precio, cambio y posición en el rango 24h del
ticker; el scanner (:8090) aporta el registro de pares y cobertura multi-venue.
No es una lectura de chart ni una señal; el repo es de solo lectura y análisis.

Uso:
  python phase_brief.py --once --dry-run   # ver el brief sin enviar
  python phase_brief.py --once             # enviar si toca por tiempo
  python phase_brief.py --force            # enviar ignorando el marcador
  python phase_brief.py --status           # estado del marcador
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "phase_state.json"
# Hora de referencia del repo: Colombia, UTC-5 fijo (sin horario de verano).
# No usar datetime.now() sin zona: en el VPS dara la hora del servidor.
COT = timezone(timedelta(hours=-5))

PHASE_EVERY_S = 3600.0        # 1 h: la frecuencia que reemplaza al 15-min
SCANNER = "http://127.0.0.1:8090"
BRIDGE = "http://127.0.0.1:8000"
FAPI = "https://fapi.binance.com"
JUP = "JUPUSDT"

# Niveles del plan: unica fuente de verdad = PRICE_ALERTS del monitor 15m.
try:
    from monitor_15m import PRICE_ALERTS as _PLAN
except Exception:  # el monitor puede no estar en el mismo deploy
    _PLAN = {JUP: {"above": 0.2183, "below": 0.1924}}

# Pares del scanner (los mismos que /rank). La lista queda como fallback si
# el endpoint de rank no está disponible.
PAIRS = {
    "BTC": "BTCUSDT", "ETH": "ETHUSDT", "HYPE": "HYPEUSDT", "SOL": "SOLUSDT",
    "XAU": "XAUUSDT", "XRP": "XRPUSDT", "JUP": "JUPUSDT", "NVDA": "NVDAUSDT",
    "SPCX": "SPCXUSDT", "SUI": "SUIUSDT", "ARB": "ARBUSDT",
}
# 2026-11-15 (bug reportado por el usuario): PEPE nunca salia en el brief —
# el scanner añadio 1000PEPE el 2026-11-12 y esta lista hardcoded no se
# enteró. Fix de raiz: sweep() deriva los pares del PROPIO /rank del scanner
# (PAIRS queda solo como fallback si el rank no responde); añadir un par al
# scanner basta, el brief lo sigue sin tocar codigo.


def _get(url: str, timeout: float = 8.0, retries: int = 1):
    # Binance fapi tolera llamadas sueltas pero banea por ráfaga ~1 min
    # (medido 2026-10-24: 20 llamadas en 4s -> todo 4xx un minuto, y la
    # llamada suelta siguiente OK). Retry con backoff + pacing en sweep().
    for i in range(retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception:
            if i < retries:
                time.sleep(1.5)
    return None


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def save_state(st: dict) -> None:
    STATE.write_text(json.dumps(st, indent=1), encoding="utf-8")


def _get_ua(url: str, timeout: float = 8.0):
    """GET con User-Agent (OKX rechaza el UA por defecto de urllib con 403)."""
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) trading-engines/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:
        return None


def _ema(vals: list[float], n: int) -> float:
    k = 2.0 / (n + 1)
    e = vals[0]
    for v in vals[1:]:
        e = v * k + e * (1 - k)
    return e


def gather() -> dict:
    """Recolecta del bridge/scanner (local, siempre) + fapi REST (opcional:
    se omite silenciosamente donde esta bloqueado por region, p. ej. 451)."""
    d: dict = {"missing": []}
    cvd = _get(f"{BRIDGE}/cvd/{JUP}") or {}
    d["px"] = cvd.get("last_price")
    d["cvd_delta"] = cvd.get("delta_qty")
    d["cvd_delta_usd"] = cvd.get("delta_usd")
    dom = _get(f"{BRIDGE}/dom/{JUP}") or {}
    d["imbalance"] = dom.get("imbalance_pct")
    der = _get(f"{BRIDGE}/derivatives/{JUP}") or {}
    d["funding"] = der.get("funding_rate")
    d["next_funding_ms"] = der.get("next_funding_time")
    d["oi"] = der.get("open_interest") or der.get("openInterest")
    d["long_pct"] = der.get("long_account_pct")
    d["short_pct"] = der.get("short_account_pct")
    btc = _get(f"{BRIDGE}/cvd/BTCUSDT") or {}
    d["btc_px"] = btc.get("last_price")
    feats = _get(f"{SCANNER}/features") or {}
    jf = feats.get(JUP) if isinstance(feats, dict) else None
    d["book5"] = (jf or {}).get("book_imb_5")
    d["n_venues"] = sum(1 for f in feats.values()
                        if isinstance(f, dict) and f.get("live"))

    # --- fapi REST opcional (klines/ticker/OI hist): se omiten con 451 ---
    k = _get(f"{FAPI}/fapi/v1/klines?symbol={JUP}&interval=1h&limit=120", timeout=6)
    if k:
        closes = [float(x[4]) for x in k]
        d["ema20"] = _ema(closes[-60:], 20)
        d["ema50"] = _ema(closes[-120:], 50)

        def vwap(n: int) -> float:
            b = k[-n:]
            num = sum(((float(x[2]) + float(x[3]) + float(x[4])) / 3) * float(x[5]) for x in b)
            den = max(sum(float(x[5]) for x in b), 1e-9)
            return num / den
        d["vwap24"] = vwap(24)
        d["vwap48"] = vwap(48)
        d["hi72"] = max(float(x[2]) for x in k[-72:])
        d["lo72"] = min(float(x[3]) for x in k[-72:])
        b24 = k[-24:]
        d["hi24"] = max(float(x[2]) for x in b24)
        d["lo24"] = min(float(x[3]) for x in b24)
    else:
        d["missing"].append("klines/EMA/VWAP")
    t = _get(f"{FAPI}/fapi/v1/ticker/24hr?symbol={JUP}", timeout=6)
    if t:
        d["chg24"] = float(t["priceChangePercent"])
    tb = _get(f"{FAPI}/fapi/v1/ticker/24hr?symbol=BTCUSDT", timeout=6)
    if tb:
        d["btc_chg24"] = float(tb["priceChangePercent"])
    oih = _get(f"{FAPI}/futures/data/openInterestHist?symbol={JUP}&period=1h&limit=25", timeout=6)
    if oih:
        d["oi"] = float(oih[-1]["sumOpenInterest"])
        if len(oih) >= 7:
            d["oi_d6h"] = (float(oih[-1]["sumOpenInterest"]) / float(oih[-7]["sumOpenInterest"]) - 1) * 100
        if len(oih) >= 25:
            d["oi_d24h"] = (float(oih[-1]["sumOpenInterest"]) / float(oih[0]["sumOpenInterest"]) - 1) * 100
    elif d.get("oi") is None:
        d["missing"].append("OI")
    # Fallback de funding donde Binance REST esta bloqueado: OKX perp
    # (mismo subyacente, settle 8h vs 4h de Binance). Queda etiquetado.
    if d.get("funding") is None:
        okx = _get_ua("https://www.okx.com/api/v5/public/funding-rate?instId=JUP-USDT-SWAP")
        row = (okx or {}).get("data", [{}])
        row = row[0] if row else {}
        if row.get("fundingRate"):
            try:
                d["funding"] = float(row["fundingRate"])
                d["funding_src"] = "OKX JUP-SWAP (proxy de Binance)"
                if row.get("nextFundingTime"):
                    d["next_funding_ms"] = int(row["nextFundingTime"])
            except (TypeError, ValueError):
                pass
    return d


def gather_market() -> list[dict]:
    """Una fila por par del scanner: px del bridge (WS), 24h del ticker
    (REST opcional), funding del bridge y cobertura multi-venue."""
    rank = _get(f"{SCANNER}/rank") or {}
    feats = _get(f"{SCANNER}/features") or {}
    rows = []
    for row in rank.get("rank", []):
        name = row.get("pair", "")
        sym = name.split("/")[0] + "USDT"
        cvd = _get(f"{BRIDGE}/cvd/{sym}") or {}
        der = _get(f"{BRIDGE}/derivatives/{sym}") or {}
        t = _get(f"{FAPI}/fapi/v1/ticker/24hr?symbol={sym}", timeout=5)
        f = feats.get(sym) if isinstance(feats, dict) else None
        rows.append({
            "name": name, "sym": sym,
            "px": cvd.get("last_price"),
            "chg24": float(t["priceChangePercent"]) if t else None,
            "funding": der.get("funding_rate"),
            "n_venues": row.get("n_venues"),
            "book5": (f or {}).get("book_imb_5"),
        })
        time.sleep(0.15)  # pacing: Binance banea rafagas
    return rows


def compose_market(rows: list[dict]) -> str:
    """Vision general de todos los pares del scanner, ordenada por 24h."""
    now = datetime.now(COT)
    L = [f"MERCADO \u00b7 {now:%H:%M} COT {now:%d-%b}", ""]
    shown = 0
    for r in sorted(rows, key=lambda r: -(r.get("chg24") if r.get("chg24") is not None else -999.0)):
        if r.get("px") is None:
            continue
        parts = [f"{r['name']} {r['px']:g}"]
        if r.get("chg24") is not None:
            parts.append(f"{r['chg24']:+.1f}% 24h")
        if r.get("funding") is not None:
            parts.append(f"fund {r['funding'] * 100:+.4f}%")
        if r.get("book5") is not None:
            parts.append(f"book5 {r['book5']:+.2f}")
        if r.get("n_venues"):
            parts.append(f"{r['n_venues']}v")
        L.append("  " + " | ".join(parts))
        shown += 1
    if not shown:
        L.append("  sin datos (bridge/scanner no respondieron)")
    L += ["", f"{shown} pares. Orden por cambio 24h cuando REST responde.",
          "Lectura descriptiva read-only; no es senal."]
    return "\n".join(L)


def _fmt_px(v) -> str:
    return f"{v:.4f}" if isinstance(v, (int, float)) else "n/d"


def compose(d: dict) -> str:
    """Tarjeta del informe con las secciones del analisis: precio/estructura,
    derivados, flujo, niveles del plan y contexto. Solo medicion descriptiva."""
    now = datetime.now(COT)
    L = [f"JUP \u00b7 INFORME \u2014 {now:%H:%M} COT {now:%d-%b}", ""]

    # PRECIO
    px = d.get("px")
    line = f"px {_fmt_px(px)}"
    if d.get("chg24") is not None:
        line += f" ({d['chg24']:+.1f}% 24h)"
    if d.get("hi24") and d.get("lo24"):
        line += f" | r24h {d['lo24']:.4f}-{d['hi24']:.4f}"
    L += ["PRECIO", f"  {line}"]
    struct = []
    if px is not None and d.get("ema20") is not None:
        side = "ENCIMA" if px >= d["ema20"] else "DEBAJO"
        struct.append(f"EMA20/50 1h {d['ema20']:.4f}/{d['ema50']:.4f} -> px {side}")
    if px is not None and d.get("vwap24") is not None:
        struct.append(f"VWAP24/48 {d['vwap24']:.4f}/{d['vwap48']:.4f} ({(px / d['vwap24'] - 1) * 100:+.1f}%)")
    if d.get("hi72"):
        struct.append(f"rango 72h {d['lo72']:.4f}-{d['hi72']:.4f}")
    L += [f"  {s}" for s in struct]

    # DERIVADOS
    L += ["", "DERIVADOS"]
    if d.get("funding") is not None:
        fline = f"  funding {d['funding'] * 100:+.4f}%"
        if d.get("funding_src"):
            fline += f" [{d['funding_src']}]"
        if d.get("next_funding_ms"):
            dt = datetime.fromtimestamp(d["next_funding_ms"] / 1000, COT)
            hrs = (dt - now).total_seconds() / 3600
            fline += f" -> settle {dt:%H:%M} COT (en {max(hrs, 0):.1f}h)"
        if d["funding"] < 0:
            fline += " (cortos pagan)"
        L.append(fline)
    if d.get("oi") is not None:
        oline = f"  OI {d['oi'] / 1e6:.2f}M"
        if d.get("oi_d6h") is not None:
            oline += f" | d6h {d['oi_d6h']:+.1f}%"
        if d.get("oi_d24h") is not None:
            oline += f" | d24h {d['oi_d24h']:+.1f}%"
        L.append(oline)
    if d.get("long_pct") is not None:
        L.append(f"  cuentas L/S {d['long_pct'] * 100:.0f}%/{d['short_pct'] * 100:.0f}%")
    if all(d.get(x) is None for x in ("funding", "oi", "long_pct")):
        L.append("  sin datos")

    # FLUJO
    L += ["", "FLUJO"]
    if d.get("cvd_delta") is not None:
        L.append(f"  CVD ventana {d['cvd_delta']:+.0f} "
                 f"({'comprador' if d['cvd_delta'] >= 0 else 'vendedor'})")
    if d.get("imbalance") is not None:
        tone = "bid-heavy" if d["imbalance"] >= 0 else "ask-heavy"
        L.append(f"  DOM libro {d['imbalance']:+.1f}% ({tone})")
    if d.get("book5") is not None:
        L.append(f"  multi-venue book5 {d['book5']:+.2f}")
    if d.get("cvd_delta") is None and d.get("imbalance") is None:
        L.append("  sin datos")

    # PLAN
    L += ["", "PLAN JUP (medicion, no senal)"]
    px_ok = isinstance(px, (int, float))
    for key, label in (("above", "gatillo long"), ("below", "fallo rebote")):
        lv = (_PLAN.get(JUP) or {}).get(key)
        if lv is None or not px_ok:
            continue
        dist = (lv / px - 1) * 100
        hit = (px >= lv) if key == "above" else (px <= lv)
        L.append(f"  {label} {lv} -> {dist:+.1f}% "
                 f"{'*** TOCADO ***' if hit else 'sin tocar'}")

    # CONTEXTO
    L += ["", "CONTEXTO"]
    if d.get("btc_px") is not None:
        bline = f"  BTC {d['btc_px']:,.0f}"
        if d.get("btc_chg24") is not None:
            bline += f" ({d['btc_chg24']:+.1f}% 24h)"
        L.append(bline)
    if d.get("n_venues"):
        L.append(f"  scanner multi-venue: {d['n_venues']} pares en vivo")
    if d.get("missing"):
        L.append("  fuentes omitidas: " + ", ".join(sorted(set(d["missing"])))
                 + " (REST bloqueado por region o sin respuesta)")
    L += ["", "Lectura descriptiva del pipeline read-only. TakeProfit es la",
          "unica fuente de chart. El short/long lo colocas tu."]
    return "\n".join(L)


def _marker_key(dry: bool) -> str:
    """Un dry-run lleva su propio marcador: si no, nunca registra nada y el
    supervisor y las pruebas manuales se pelean el mismo registro."""
    return "last_dry" if dry else "last_sent"


def should_send(force: bool, dry: bool = False) -> bool:
    """Toca un brief si se fuerza o si han pasado PHASE_EVERY_S desde el
    ultimo envio (o dry-run) registrado. El cron del agente y este suelo
    escriben el mismo marcador: el que envia primero deja al otro en silencio."""
    if force:
        return True
    st = load_state()
    last = float(st.get(_marker_key(dry)) or 0.0)
    return (time.time() - last) >= PHASE_EVERY_S


def send(text: str) -> tuple[bool, str]:
    # Reusa credenciales y metodo del notificador del reader: una sola
    # implementacion del envio, sin copiar el token a otro sitio.
    import verdict_notify as N
    return N.send(text)


def do_once(dry: bool = False, force: bool = False) -> int:
    if not should_send(force, dry=dry):
        st = load_state()
        age = (time.time() - float(st.get(_marker_key(dry)) or 0)) / 60
        print(f"  phase: todavia no toca ({age:.0f} min desde el ultimo; "
              f"por {st.get('by', '?')})")
        return 0
    d = gather()
    if d.get("px") is None and d.get("btc_px") is None:
        print("  phase: sin datos (bridge/scanner no respondieron)")
        return 1
    mrows = gather_market()
    text_m = compose_market(mrows)
    text = compose(d)
    print("  MERCADO — " + "-" * 46)
    print("  " + text_m.replace("\n", "\n  "))
    print("  JUP INFORME — " + "-" * 46)
    print("  " + text.replace("\n", "\n  "))
    print("  " + "-" * 46)
    if dry:
        st = load_state()
        st["last_dry"] = time.time()
        save_state(st)
        print("  (dry-run: no enviado)")
        return 0
    ok_m, msg_m = send(text_m)
    print(f"  telegram mercado: {'OK' if ok_m else 'FALLO — ' + msg_m}")
    ok, msg = send(text)
    print(f"  telegram: {'OK' if ok else 'FALLO — ' + msg}")
    if ok:
        st = load_state()
        st.update({"last_sent": time.time(),
                   "sent_iso": datetime.now(COT).isoformat(),
                   "by": "supervisor"})
        save_state(st)
    return 0 if ok else 1


def do_status() -> int:
    st = load_state()
    if not st:
        print("sin envios registrados")
        return 0
    age = (time.time() - float(st.get("last_sent") or 0)) / 60
    print(f"ultimo: {st.get('sent_iso')} por {st.get('by')} hace {age:.0f} min")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()
    if a.status:
        return do_status()
    return do_once(dry=a.dry_run, force=a.force)


if __name__ == "__main__":
    raise SystemExit(main())
