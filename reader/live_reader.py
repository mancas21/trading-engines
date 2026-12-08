"""Read-only live market snapshot from the retained provider set.

Collects Binance Futures (book, trades/CVD and derivatives), scanner
cross-venue features, and CoinGecko quote/macro context. It does not read or
reconstruct chart structure; TakeProfit is the only chart source. A missing
source is explicitly reported; no source is imputed. There are no scores,
verdicts, order signals, or trading actions.

Usage: python live_reader.py --symbol BTCUSDT --text
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRIDGE = "http://127.0.0.1:8000"
# 2026-10-11: ENGINE (:8081, Quant Alert Engine) eliminado de este modulo.
# QAE es manual-only y no es fuente de nada. src_macro() va a CoinGecko directo.
STALE_S = 300.0



def _json(url: str, timeout: float = 20.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        return {"_error": f"{type(e).__name__}: {str(e)[:70]}"}


def src_binance(symbol: str) -> dict:
    """Read Binance market-data service. No ATAS interpretation is applied."""
    sym = symbol.upper()
    routes = {"indicators": f"{BRIDGE}/indicators/{sym}", "dom": f"{BRIDGE}/dom/{sym}",
              "cvd": f"{BRIDGE}/cvd/{sym}", "derivatives": f"{BRIDGE}/derivatives/{sym}"}
    result = {name: _json(url) for name, url in routes.items()}
    for value in result.values():
        value["ok"] = not bool(value.get("_error"))
    result["ok"] = all(value["ok"] for value in result.values())
    return result


def src_scanner(symbol: str) -> dict:
    pair = symbol.upper().removesuffix("USDT") + "/USD"
    data = _json(f"http://127.0.0.1:8090/features?pair={pair}")
    if data.get("_error"):
        return {"ok": False, "source": "scanner_multi_venue", "pair": pair, "error": data["_error"]}
    feature = data.get(pair)
    if not isinstance(feature, dict):
        return {"ok": False, "source": "scanner_multi_venue", "pair": pair,
                "error": "scanner devolvió un payload sin la pareja solicitada"}
    feature.update({"ok": bool(feature.get("live")), "source": "scanner_multi_venue", "pair": pair})
    return feature


def _target_symbol() -> str | None:
    """Use an explicit env setting only; never infer a symbol from another feed."""
    return os.getenv("MARKET_DATA_SYMBOL") or None


# ── Fuente 3: precios 24h (CoinGecko) + breadth (el DOM del bridge) ──
#
# La fuente se llamaba `src_binance` y el render decía "BINANCE 24h", pero el
# endpoint era CoinGecko desde siempre. En un pipeline cuya regla central es
# que cada dato dice de dónde viene, una etiqueta que nombra un venue que NO
# sirvió el dato es el mismo defecto que un valor imputado — se corrige el
# nombre, no la proveniencia.
# Ticker de ATAS -> id de CoinGecko. Hace falta para que el contexto de 24 h
# describa el activo ANALIZADO. Antes la funcion pedia bitcoin,ripple,solana
# fijos: con el chart en JUPUSDT devolvia el cambio de SOL y nadie lo notaba,
# porque el numero se leia igual de plausible.
_CG_BY_TICKER = {
    "XRPUSDT": "ripple",
    "JUPUSDT": "jupiter-exchange-solana",
    "ARBUSDT": "arbitrum",
    "BTCUSDT": "bitcoin",
    "ETHUSDT": "ethereum",
    "SOLUSDT": "solana",
    "HYPEUSDT": "hyperliquid",
    "SUIUSDT": "sui",
    "LINKUSDT": "chainlink",
}


def src_prices_24h(symbol: str | None = None) -> dict:
    """Precio y cambio de 24 h del activo ANALIZADO (+ bitcoin como referencia).

    2026-10-15 — TIENE QUE RECIBIR EL SIMBOLO. Ped'ia 3 ids fijos y devolvia el
    cambio de SOL con el chart en JUPUSDT: el contexto describia otro activo.
    Ademas, el error iba en `price_error` mientras quien lee mira `error`, as�
    que un fallo se ve'ia como "fuente ausente" sin motivo.
    """
    out = {"ok": False, "source": "coingecko"}
    ticker = str(symbol or "").upper()
    cg_id = _CG_BY_TICKER.get(ticker)
    out["cg_id"] = cg_id
    if cg_id is None:
        # Sin id no hay precio del activo analizado. Antes esto dejaba ok=True
        # con solo bitcoin: el mismo defecto que el de SOL por JUP.
        out["error"] = f"sin id de CoinGecko para {ticker or '?'}: no hay precio 24h del activo analizado"
        out["price_error"] = out["error"]
    else:
        ids = "bitcoin" + ("," + cg_id if cg_id != "bitcoin" else "")
        try:
            with urllib.request.urlopen(
                    "https://api.coingecko.com/api/v3/simple/price?ids=" + ids +
                    "&vs_currencies=usd&include_24hr_change=true", timeout=20) as r:
                prices = json.loads(r.read().decode())
            if cg_id not in prices:
                raise ValueError(f"CoinGecko no devolvio {cg_id}")
            out["prices"] = prices
            out["ok"] = True
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {str(e)[:60]}"
            out["price_error"] = out["error"]
    d = _json(f"{BRIDGE}/dom")
    ds = d.get("dom") or d
    out["dom_source"] = d.get("source") or (ds.get("source") if isinstance(ds, dict) else None)
    if isinstance(ds, dict):
        rows = [(v.get("imbalance_pct"), k) for k, v in ds.items()
                if isinstance(v, dict) and isinstance(v.get("imbalance_pct"), (int, float))]
        rows.sort()
        out["breadth"] = {k: imb for imb, k in rows}
        out["negative"] = sum(1 for i, _ in rows if i < 0)
        out["total"] = len(rows)
    return out


# ── Fuente 4: Macro (contexto, vía el motor) ──
def src_macro() -> dict:
    """Macro REST directo. 2026-10-11: ya no consulta QAE (:8081).

    QAE paso a modo manual, asi que leer su /health no es una fuente de datos
    sino una medida de si el usuario abrio una app. Se sustituyo por
    CoinGecko directo, que es la unica pieza de macro que el pipeline de QAE
    aportaba y que se puede leer sin el.
    """
    try:
        d = _json("https://api.coingecko.com/api/v3/simple/price"
                  "?ids=ripple,bitcoin,ethereum&vs_currencies=usd"
                  "&include_24hr_change=true&include_24hr_vol=true", timeout=15.0)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:80]}"}
    if d.get("_error"):
        return {"ok": False, "error": d["_error"]}
    rows = {k: {"usd": (v or {}).get("usd"),
                "change_24h": (v or {}).get("usd_24h_change"),
                "vol_24h": (v or {}).get("usd_24h_vol")}
            for k, v in d.items() if isinstance(v, dict)}
    return {"ok": bool(rows), "source": "coingecko", "coins": rows}


def read_all(symbol: str | None = None) -> dict:
    t0 = time.time()
    sym = (symbol or _target_symbol() or "").upper()
    if not sym:
        raise ValueError("Indique --symbol; no se elige un objetivo automáticamente.")
    sources = {
        "binance": src_binance(sym),
        "scanner": src_scanner(sym),

        "prices_24h": src_prices_24h(symbol=sym),
        "macro": src_macro(),
    }
    missing = [name for name, source in sources.items() if not source.get("ok")]
    return {
        "ts": t0, "elapsed_s": round(time.time() - t0, 2), "symbol": sym,
        "sources_present": [name for name in sources if name not in missing],
        "sources_missing": missing, "complete": not missing, "sources": sources,
        "chart_source": "TakeProfit", "chart_data_included": False,
        "disclaimer": "Lectura de datos, no señal ni recomendación de operación.",
    }


def render(result: dict) -> str:
    lines = [f"LECTURA {time.strftime('%Y-%m-%d %H:%M:%S')} — {result['symbol']}",
             f"Fuentes: {len(result['sources_present'])}/{len(result['sources'])}" +
             (f"; no disponibles: {', '.join(result['sources_missing'])}" if result['sources_missing'] else ""), ""]
    lines.append("Charts: TakeProfit como única fuente; este snapshot no consume velas.")
    for name, data in result["sources"].items():
        if not data.get("ok"):
            lines.append(f"{name}: NO DISPONIBLE — {data.get('error', data.get('_error', 'sin detalle'))}")
        elif name == "binance":
            ind, cvd, dom, deriv = (data[key] for key in ("indicators", "cvd", "dom", "derivatives"))
            lines.append(f"Binance Futures: precio {ind.get('price', {}).get('last')} | CVD Δqty {cvd.get('delta_qty')} | DOM imbalance {dom.get('imbalance_pct')}% | funding {deriv.get('funding_rate')} | OI {deriv.get('open_interest')}")
        elif name == "scanner":
            lines.append(f"Scanner {data['pair']}: {data.get('n_venues')} venues; order-book imbalance por venue {json.dumps(data.get('book_imb_5', {}), ensure_ascii=False)}")
        elif name == "prices_24h":
            lines.append(f"CoinGecko 24h: {json.dumps(data.get('prices', {}), ensure_ascii=False)} | DOM breadth negativo {data.get('negative')}/{data.get('total')} (source {data.get('dom_source')})")
        elif name == "macro":
            lines.append(f"CoinGecko macro: {json.dumps(data.get('coins', {}), ensure_ascii=False)}")
    lines.extend(["", result["disclaimer"]])
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--text", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--symbol", help="Símbolo Binance Futures (ej. BTCUSDT)")
    a = ap.parse_args()
    r = read_all(a.symbol)
    if a.out:
        Path(a.out).write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    if a.text:
        print(render(r))
    elif not a.out:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())