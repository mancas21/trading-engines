#!/usr/bin/env python3
"""Bot Telegram de dos vias del reader — responde comandos con datos del pipeline.

DOCTRINA
========
Solo lectura y medicion: el bot responde con lo que el pipeline ve, nunca
ejecuta ordenes ni sugiere entradas. El envio usa el camino unico
(verdict_notify.send) y las credenciales del .env del bridge (nunca las
imprime). Solo atiende al chat configurado en TELEGRAM_CHAT_ID: mensajes
de otros chats se ignoran (el bot no es publico).

Uso:
  python telegram_bot.py            # long-polling 24/7 (unit systemd)
  python telegram_bot.py --once     # procesa lo pendiente y sale (prueba)
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import verdict_notify as N  # camino unico de envio + credenciales

API = "https://api.telegram.org"
COT = timezone(timedelta(hours=-5))
BRIDGE = "http://127.0.0.1:8000"
SCANNER = "http://127.0.0.1:8090"
JUP = "JUPUSDT"

HELP = (
    "Comandos del bot (solo lectura):\n"
    "  /informe o /jup \u2014 tarjeta completa de JUP\n"
    "  /mercado o /pares \u2014 vision general de todos los pares\n"
    "  /plan \u2014 niveles del plan JUP vs precio actual\n"
    "  /status \u2014 salud del pipeline (bridge/scanner/monitor)\n"
    "  /help \u2014 esta ayuda\n\n"
    "Tambien entiendo texto suelto: 'precio', 'funding', 'plan', 'mercado'."
)


def _creds() -> tuple[str, str]:
    tok, cid = N.telegram_creds()
    if not tok or not cid:
        raise SystemExit("falta TELEGRAM_TOKEN/TELEGRAM_CHAT_ID en market-data-bridge/.env")
    return tok, cid


def _api(tok: str, method: str, payload: dict | None = None, timeout: float = 35.0):
    url = f"{API}/bot{tok}/{method}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _get(url: str, timeout: float = 8.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:
        return None


def cmd_jup() -> str:
    import phase_brief
    d = phase_brief.gather()
    if d.get("px") is None and d.get("btc_px") is None:
        return "pipeline sin datos (bridge/scanner no respondieron)"
    return phase_brief.compose(d)


def cmd_mercado() -> str:
    import phase_brief
    rows = phase_brief.gather_market()
    return phase_brief.compose_market(rows)


def cmd_plan() -> str:
    from monitor_15m import PRICE_ALERTS
    cvd = _get(f"{BRIDGE}/cvd/{JUP}") or {}
    px = cvd.get("last_price")
    now = datetime.now(COT)
    L = [f"PLAN JUP \u2014 {now:%H:%M} COT", ""]
    if px is None:
        L.append("precio no disponible (bridge sin respuesta)")
        return "\n".join(L)
    for sym, levels in PRICE_ALERTS.items():
        for key, label in (("above", "gatillo long"), ("below", "fallo")):
            lv = levels.get(key)
            if lv is None:
                continue
            dist = (lv / px - 1) * 100
            hit = (px >= lv) if key == "above" else (px <= lv)
            L.append(f"{sym} {label} {lv} -> {dist:+.1f}% "
                     f"{'*** TOCADO ***' if hit else 'sin tocar'}")
    L += ["", f"px actual {px}", "Medicion de cruces; el short/long lo colocas tu."]
    return "\n".join(L)


def cmd_status() -> str:
    now = datetime.now(COT)
    L = [f"STATUS \u2014 {now:%H:%M} COT", ""]
    h = _get(f"{BRIDGE}/health")
    if isinstance(h, dict) and "symbols" in h:
        live = sum(1 for v in h["symbols"].values() if v.get("trades_live"))
        L.append(f"bridge :8000 OK \u2014 {live}/{len(h['symbols'])} pares con trades vivos")
    else:
        L.append("bridge :8000 SIN RESPUESTA")
    s = _get(f"{SCANNER}/health")
    L.append("scanner :8090 OK" if s else "scanner :8090 SIN RESPUESTA")
    log = HERE / "monitor.log"
    if log.exists():
        try:
            last = log.read_text(encoding="utf-8").strip().splitlines()[-1]
            row = json.loads(last)
            age_min = (datetime.now(COT) - datetime.fromisoformat(row["ts"])).total_seconds() / 60
            L.append(f"monitor: ultimo snapshot hace {age_min:.0f} min")
        except Exception:
            L.append("monitor: log ilegible")
    else:
        L.append("monitor: sin log aun")
    L += ["", "Solo lectura: este bot nunca ejecuta ordenes."]
    return "\n".join(L)


def route(text: str) -> str:
    t = (text or "").strip().lower()
    if t.startswith("/jup") or t.startswith("/informe") or "informe de jup" in t:
        return cmd_jup()
    if t.startswith("/mercado") or t.startswith("/pares") or "mercado" in t or "pares" in t:
        return cmd_mercado()
    if t.startswith("/plan") or "plan" in t or "nivel" in t:
        return cmd_plan()
    if t.startswith("/status") or "status" in t or "estado" in t:
        return cmd_status()
    if t.startswith("/help") or t.startswith("/start") or "ayuda" in t:
        return HELP
    if "precio" in t or "px" in t:
        return cmd_jup()
    if "funding" in t or "oi" in t or "interes abierto" in t:
        return cmd_jup()
    return "No entendi. " + HELP


def process_updates(tok: str, cid: str, updates: list[dict]) -> int:
    """Devuelve el offset siguiente. Ignora chats distintos al configurado."""
    offset = 0
    for u in updates:
        offset = u["update_id"] + 1
        msg = u.get("message") or {}
        chat = str((msg.get("chat") or {}).get("id", ""))
        text = msg.get("text", "")
        if chat != str(cid):
            continue  # solo el chat configurado
        try:
            reply = route(text)
        except Exception as e:
            reply = f"error generando respuesta: {type(e).__name__}: {str(e)[:80]}"
        ok, why = N.send(reply[:4000])
        print(f"{datetime.now(COT):%H:%M:%S} <- {text!r:.40} | {'OK' if ok else 'FALLO ' + why}",
              flush=True)
    return offset


def main() -> int:
    once = "--once" in sys.argv
    tok, cid = _creds()
    offset = 0
    while True:
        try:
            j = _api(tok, "getUpdates", {"offset": offset, "timeout": 25}, timeout=35)
            updates = (j or {}).get("result", [])
            if updates:
                offset = process_updates(tok, cid, updates)
        except Exception as e:
            print(f"poll error: {type(e).__name__}: {str(e)[:80]}", flush=True)
            time.sleep(5)
            continue
        if once:
            return 0
        time.sleep(1)


if __name__ == "__main__":
    raise SystemExit(main())
