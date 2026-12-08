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
FAPI = "https://fapi.binance.com"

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


def sweep() -> list[dict]:
    """Una fila por par: ticker 24h en vivo + cobertura actual del scanner."""
    rank = {}
    r = _get(f"{SCANNER}/rank")
    for row in (r or {}).get("rank", []):
        rank[row["pair"].split("/")[0]] = row
    pairs = {name: name + "USDT" for name in rank} or PAIRS
    rows = []
    for name, sym in pairs.items():
        t = _get(f"{FAPI}/fapi/v1/ticker/24hr?symbol={sym}", retries=2)
        time.sleep(0.4)
        if not t:
            continue
        last = float(t["lastPrice"]); hi = float(t["highPrice"]); lo = float(t["lowPrice"])
        pos = (last - lo) / (hi - lo) if hi > lo else 0.5
        sc = rank.get(name) or {}
        rows.append({
            "name": name, "last": last, "pos": pos,
            "chg": float(t["priceChangePercent"]),
            "n_venues": sc.get("n_venues"),
        })
    return rows


def classify(r: dict) -> tuple[str, str]:
    """Bucket descriptivo del cambio 24h; no infiere tendencia de velas."""
    if r["chg"] >= 1.0:
        return "up", "cambio positivo 24h"
    if r["chg"] <= -1.0:
        return "down", "cambio negativo 24h"
    return "mixed", "variación moderada 24h"


GROUP_ORDER = [
    ("up", "CAMBIO POSITIVO 24H"),
    ("mixed", "CAMBIO MODERADO 24H"),
    ("down", "CAMBIO NEGATIVO 24H"),
]


def compose(rows: list[dict]) -> str:
    groups: dict[str, list[str]] = {k: [] for k, _ in GROUP_ORDER}
    for r in rows:
        g, label = classify(r)
        signo = "+" if r["chg"] >= 0 else ""
        groups[g].append(
            f"{r['name']} {r['last']:g} — {label} "
            f"({signo}{r['chg']:.1f}% 24h, posición {r['pos']:.0%} del rango 24h)")
    L = [f"SNAPSHOT 24H — {datetime.now(COT):%H:%M} COT", ""]
    for key, title in GROUP_ORDER:
        if groups[key]:
            L.append(title)
            L.extend(groups[key])
            L.append("")
    live = [r for r in rows if r["n_venues"] is not None]
    if live:
        det = ", ".join(f"{r['name']} {r['n_venues']}v" for r in live
                        if (r["n_venues"] or 0) >= 1)
        L.append(f"Scanner multi-venue midiendo {len(live)} pares" +
                 (f" ({det})" if det else ""))
    L.append("Fuentes: ticker Binance Futures 24h + scanner. Sin velas ni estructura; "
             "TakeProfit es la única fuente de chart. Lectura descriptiva, no señal.")
    return "\n".join(L)


def _marker_key(dry: bool) -> str:
    # Un dry-run lleva su propio marcador: si no, nunca registra nada y el
    # bucle del supervisor vuelve a barrer Binance en cada tick (30 s).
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
    rows = sweep()
    if not rows:
        print("  phase: sin datos (ni Binance ni scanner respondieron)")
        return 1
    text = compose(rows)
    print("  SNAPSHOT 24H — " + "-" * 46)
    print("  " + text.replace("\n", "\n  "))
    print("  " + "-" * 46)
    if dry:
        st = load_state()
        st["last_dry"] = time.time()
        save_state(st)
        print("  (dry-run: no enviado)")
        return 0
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
