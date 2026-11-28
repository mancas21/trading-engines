"""Cliente Coinglass — fuente de derivados cross-exchange (solo lectura).

FUENTE (2026-11-28, doctrina de solo-lectura): datos de mercado, no señales.
Lo que trae y ninguna fuente local tiene: funding POR EXCHANGE (no solo el
agregado de Binance), OI por exchange, liquidaciones 1/4/12/24h del mercado
entero, long/short de cuentas y Fear & Greed.

SEGURIDAD (Mimosa, auditoría 2026-11-28):
- Host FIJO https://open-api-v4.coinglass.com — la URL nunca se arma con
  datos del usuario; solo scheme https, un solo host, sin redirects.
- Params validados: symbol/pair/exchange solo [A-Z0-9]; la API key se valida
  antes de entrar al header y NUNCA se imprime ni se escribe.
- Envelope oficial: {"code":"0","data":...}; cualquier otro code es un error
  honesto (rate limit, plan, key).

DOCS: https://docs.coinglass.com/reference/getting-started-with-your-api
Plan Hobbyist (30 req/min) -> pacing 2.1 s entre llamadas del board.

Uso:
  python reader/coinglass.py --fear                 # Fear & Greed (7 últimos)
  python reader/coinglass.py --funding BTC          # funding por exchange
  python reader/coinglass.py --oi BTC               # OI por exchange (USD)
  python reader/coinglass.py --liq                  # liquidaciones 1/4/12/24h (todas las monedas)
  python reader/coinglass.py --liq-hist BTC         # liquidaciones agregadas 1h x24
  python reader/coinglass.py --ls BTC               # long/short cuentas (Binance 1h x24)
  python reader/coinglass.py --taker BTC            # taker buy/sell (Binance 1h x24)
  python reader/coinglass.py --board                # sweep de los pares del scanner

La key vive en COINGLASS_API_KEY (atas-bridge/.env o env del proceso).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))     # permite `python -I reader/coinglass.py` y -m

# ── hardening de red: host constante, params validados, sin redirects ───────
_CG_HOST = "open-api-v4.coinglass.com"
_CG_KEY_RE = re.compile(r"^[A-Za-z0-9._-]{16,120}$")
_SYM_RE = re.compile(r"^[A-Z0-9]{1,20}$")
_EXCH_RE = re.compile(r"^[A-Za-z0-9_-]{1,30}$")
_INTERVAL_RE = re.compile(r"^[0-9]+[mhd]$")

PACING_S = 2.1        # Hobbyist: 30 req/min


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _load_key() -> str:
    """COINGLASS_API_KEY del env del proceso o de atas-bridge/.env (canónico).
    Reusa el loader de verdict_notify (una sola implementacion del .env)."""
    import os
    k = os.environ.get("COINGLASS_API_KEY", "")
    if k:
        return k
    try:
        from verdict_notify import load_env
        return load_env().get("COINGLASS_API_KEY", "")
    except Exception:
        return ""


def _sym(v: str) -> str:
    """Canoniza BTC / btc / BTCUSDT -> BTC (Coinglass usa el simbolo base)."""
    s = str(v).upper().strip()
    if s.endswith("USDT"):
        s = s[:-4]
    if not _SYM_RE.match(s):
        raise ValueError(f"simbolo no permitido: {v!r}")
    return s


def _param(v: str, pattern: re.Pattern, what: str) -> str:
    s = str(v).strip()
    if not pattern.match(s):
        raise ValueError(f"{what} no permitido: {v!r}")
    return s


def get(path: str, params: dict | None = None) -> dict:
    """GET al host fijo con la key en el header. Devuelve data o dict error."""
    key = _load_key()
    if not _CG_KEY_RE.match(key or ""):
        return {"error": "COINGLASS_API_KEY ausente o invalida "
                         "(pegarla en atas-bridge/.env)"}
    qs = urllib.parse.urlencode(params or {})
    url = f"https://{_CG_HOST}{path}" + (f"?{qs}" if qs else "")
    req = urllib.request.Request(
        url, method="GET",
        headers={"CG-API-KEY": key, "Accept": "application/json",
                 "User-Agent": "trading-engines-reader/1.0"})
    try:
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(req, timeout=20) as r:
            env = json.loads(r.read().decode())
    except Exception as e:
        return {"error": f"{type(e).__name__}: {str(e)[:120]}"}
    code = str(env.get("code", ""))
    if code != "0":
        return {"error": f"coinglass code={code}: {env.get('msg') or env.get('success')}"}
    return env.get("data")


# ── endpoints implementados (paths de docs.coinglass.com/reference) ─────────

def funding(symbol: str) -> dict:
    """Funding actual POR EXCHANGE (rate %, intervalo, proximo settlement)."""
    return get("/api/futures/funding-rate/exchange-list",
               {"symbol": _sym(symbol)})


def oi_by_exchange(symbol: str) -> dict:
    """OI actual por exchange, en USD."""
    return get("/api/futures/open-interest/exchange-list",
               {"symbol": _sym(symbol)})


def liq_coin_list(exchange: str = "Binance") -> dict:
    """Liquidaciones totales/long/short a 1/4/12/24h, TODAS las monedas de un
    exchange. Una sola llamada cubre el tablero completo."""
    return get("/api/futures/liquidation/coin-list",
               {"exchange": _param(exchange, _EXCH_RE, "exchange")})


def liq_history(symbol: str, interval: str = "1h", limit: int = 24) -> dict:
    """Liquidaciones agregadas (long/short USD) por intervalo."""
    return get("/api/futures/liquidation/aggregated-history",
               {"symbol": _sym(symbol),
                "interval": _param(interval, _INTERVAL_RE, "interval"),
                "limit": str(int(limit))})


def long_short(symbol: str, exchange: str = "Binance",
               interval: str = "1h", limit: int = 24) -> dict:
    """Ratio global de cuentas long/short por exchange."""
    return get("/api/futures/global-long-short-account-ratio/history",
               {"exchange": _param(exchange, _EXCH_RE, "exchange"),
                "symbol": _sym(symbol),
                "interval": _param(interval, _INTERVAL_RE, "interval"),
                "limit": str(int(limit))})


def taker_buy_sell(symbol: str, exchange: str = "Binance",
                   interval: str = "1h", limit: int = 24) -> dict:
    """Volumen taker buy/sell en USD por intervalo (par)."""
    return get("/api/futures/v2/taker-buy-sell-volume/history",
               {"exchange": _param(exchange, _EXCH_RE, "exchange"),
                "symbol": _sym(symbol) + "USDT",
                "interval": _param(interval, _INTERVAL_RE, "interval"),
                "limit": str(int(limit))})


def fear_greed() -> dict:
    """Historial completo del Crypto Fear & Greed Index (sin params)."""
    return get("/api/index/fear-greed-history")


def whoami() -> dict:
    """Estado de la suscripción de la key (diagnóstico: si dice 'Invalid API
    key' mientras el resto dice 'Upgrade plan', la key NO es del API v4)."""
    return get("/api/user/account/subscription")


# ── CLI ─────────────────────────────────────────────────────────────────────

def _print(label: str, data: dict) -> None:
    print(f"── {label} " + "─" * max(0, 50 - len(label)))
    if "error" in data:
        print("  ERROR:", data["error"])
    else:
        print(json.dumps(data, ensure_ascii=False, indent=1)[:4000])


def board() -> None:
    """Sweep de los pares del scanner: funding agregado + OI total + liq 24h."""
    import urllib.request as _u
    try:
        with _u.urlopen("http://127.0.0.1:8090/rank", timeout=5) as r:
            pairs = [row["pair"].split("/")[0]
                     for row in json.loads(r.read().decode()).get("rank", [])]
    except Exception:
        pairs = ["BTC", "ETH", "SOL", "XRP", "SUI", "ARB", "1000PEPE",
                 "JUP", "HYPE", "XAU", "NVDA", "SPCX"]
    liq_all = liq_coin_list("Binance")
    rows = {}
    for i, name in enumerate(pairs):
        if i:
            time.sleep(PACING_S)
        f = funding(name)
        o = oi_by_exchange(name)
        rates = [x.get("rate") for x in (f or []) if isinstance(x, dict)
                 and x.get("rate") is not None] if isinstance(f, list) else []
        oi_usd = sum(float(x.get("openInterestUsd") or 0)
                     for x in (o or []) if isinstance(x, dict))
        lq = None
        if isinstance(liq_all, list):
            row = next((x for x in liq_all
                        if str(x.get("symbol", "")).upper() == name), None)
            if row:
                lq = {"h24_long": row.get("h24LongUsd"),
                      "h24_short": row.get("h24ShortUsd")}
        rows[name] = {"fund_avg": round(sum(rates) / len(rates), 6) if rates else None,
                      "oi_usd_m": round(oi_usd / 1e6, 1) if oi_usd else None,
                      "liq24": lq}
    print(json.dumps(rows, ensure_ascii=False, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser(description="fuente Coinglass (solo lectura)")
    ap.add_argument("--funding", metavar="SYM")
    ap.add_argument("--oi", metavar="SYM")
    ap.add_argument("--liq", nargs="?", const="Binance", metavar="EXCH")
    ap.add_argument("--liq-hist", metavar="SYM")
    ap.add_argument("--ls", metavar="SYM")
    ap.add_argument("--taker", metavar="SYM")
    ap.add_argument("--fear", action="store_true")
    ap.add_argument("--whoami", action="store_true",
                    help="estado de la suscripción de la key")
    ap.add_argument("--board", action="store_true")
    a = ap.parse_args()
    if a.board:
        board()
    elif a.funding:
        _print(f"funding {a.funding}", funding(a.funding))
    elif a.oi:
        _print(f"OI {a.oi}", oi_by_exchange(a.oi))
    elif a.liq:
        _print(f"liquidaciones {a.liq}", liq_coin_list(a.liq))
    elif a.liq_hist:
        _print(f"liq-hist {a.liq_hist}", liq_history(a.liq_hist))
    elif a.ls:
        _print(f"long/short {a.ls}", long_short(a.ls))
    elif a.taker:
        _print(f"taker {a.taker}", taker_buy_sell(a.taker))
    elif a.whoami:
        _print("suscripción", whoami())
    elif a.fear:
        fg = fear_greed()
        if isinstance(fg, list) and fg:
            tail = fg[-7:]
            _print("fear & greed (7 ultimos)",
                   [{"ds": x.get("creatTime") or x.get("ds"),
                     "index": x.get("index") or x.get("value")} for x in tail])
        else:
            _print("fear & greed", fg if isinstance(fg, dict) else {"data": fg})
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
