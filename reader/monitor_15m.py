#!/usr/bin/env python3
"""Monitor read-only del pipeline: captura un snapshot cada 15 min.

Graba JSON por ciclo en monitor_snapshots/ y un log acumulado monitor.log.
Sin señales ni veredictos: solo medición de las fuentes retenidas.
"""
from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "monitor_snapshots"
LOG = HERE / "monitor.log"
INTERVAL_S = 900.0
COT = timezone(timedelta(hours=-5))  # Colombia: UTC-5 fijo, sin horario de verano

# Niveles vigilados: medicion de cruces, no senales. Se registran en el log
# y en el snapshot cuando el precio los toca o cruza.
PRICE_ALERTS = {
    # Plan capitulacion 2026-12-05: invalidacion short 0.1837-0.1944,
    # target extendido 0.1524 (piso estadistico 10d), piso del dia 0.1695.
    "JUPUSDT": {"above": 0.2183, "below": 0.1924},
}
BRIDGE = "http://127.0.0.1:8000"
SCANNER = "http://127.0.0.1:8090"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "HYPEUSDT", "XAUUSDT", "JUPUSDT",
          # 2026-12-08: cobertura completa del bridge (12/12), antes faltaban 5
          "SUIUSDT", "ARBUSDT", "1000PEPEUSDT", "SPCXUSDT", "NVDAUSDT"]

OUT.mkdir(exist_ok=True)


def get(url: str, timeout: float = 15.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"_error": f"{type(e).__name__}: {str(e)[:70]}"}


def snapshot() -> dict:
    s: dict = {"ts": datetime.now(COT).isoformat(timespec="seconds")}
    h_b = get(f"{BRIDGE}/health")
    s["bridge_ok"] = isinstance(h_b, dict) and "_error" not in h_b
    s["scanner_ok"] = bool(get(f"{SCANNER}/health"))
    dom = get(f"{BRIDGE}/dom").get("dom", {})
    s["dom"] = {k: {"imbalance_pct": v.get("imbalance_pct"), "best_bid": v.get("best_bid")}
                for k, v in dom.items() if isinstance(v, dict) and v.get("available")}
    s["cvd"] = {sym: {"delta_qty": (c := get(f"{BRIDGE}/cvd/{sym}")).get("delta_qty"),
                      "delta_usd": c.get("delta_usd"), "last": c.get("last_price")}
                for sym in SYMBOLS}
    s["derivs"] = {sym: {"funding": (d := get(f"{BRIDGE}/derivatives/{sym}")).get("funding_rate", d.get("funding")),
                         "oi": d.get("open_interest") or d.get("openInterest")}
                   for sym in SYMBOLS}
    feats = get(f"{SCANNER}/features")
    s["scanner"] = {p: {"live": f.get("live"), "book5": f.get("book_imb_5"),
                        "flow": f.get("flow_by_venue")}
                    for p, f in feats.items() if isinstance(f, dict)}
    s["alerts"] = {}
    for sym, levels in PRICE_ALERTS.items():
        last_px = s.get("cvd", {}).get(sym, {}).get("last")
        if last_px is None:
            continue
        hit = {}
        if "above" in levels and last_px >= levels["above"]:
            hit["above"] = levels["above"]
        if "below" in levels and last_px <= levels["below"]:
            hit["below"] = levels["below"]
        s["alerts"][sym] = hit
    return s


def notify_alert(px, alerts: dict) -> None:
    """Envia la alerta por Telegram via el camino unico (verdict_notify.send).
    Best-effort: un fallo de red nunca debe tumbar el ciclo del monitor."""
    try:
        import verdict_notify as N
        parts = ", ".join(f">{v}" if k == "above" else f"<{v}"
                          for k, v in alerts.items())
        N.send(f"ALERTA JUP {parts} | px {px} | {datetime.now(COT).isoformat(timespec='seconds')}")
    except Exception:
        pass


def main() -> None:
    # Deduplicacion: solo se envia al CAMBIAR el estado de alerta (o al volver
    # a rango, lo que rearma). El log local sigue registrando cada ciclo.
    last_alert: dict = {}
    while True:
        try:
            s = snapshot()
            stamp = s["ts"].replace(":", "").replace("-", "")
            (OUT / f"snap_{stamp}.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
            with LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(s) + "\n")
            alert_line = ""
            alerts = s.get("alerts", {}).get("JUPUSDT")
            if alerts:
                parts = [f">{v}" if k == "above" else f"<{v}" for k, v in alerts.items()]
                alert_line = "  ALERTA JUP " + ", ".join(parts)
                if alerts != last_alert.get("JUPUSDT"):
                    notify_alert(s.get("cvd", {}).get("JUPUSDT", {}).get("last"), alerts)
                    last_alert["JUPUSDT"] = alerts
            else:
                last_alert.pop("JUPUSDT", None)
            print(s["ts"], "ok" if s["bridge_ok"] and s["scanner_ok"] else "degraded", alert_line, flush=True)
        except Exception as e:
            with LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": datetime.now(COT).isoformat(),
                                    "_monitor_error": str(e)[:120]}) + "\n")
        time.sleep(INTERVAL_S)


if __name__ == "__main__":
    main()
