"""Read-only Binance Futures market-data service (no desktop exporter)."""
from __future__ import annotations

import asyncio
import json
import os
import time
from urllib.request import Request, urlopen

import uvicorn
import websockets
from fastapi import FastAPI, HTTPException

from core import MarketState

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
SYMBOLS = tuple(x.strip().upper() for x in os.getenv(
    "BINANCE_SYMBOLS",
    "BTCUSDT,ETHUSDT,HYPEUSDT,SOLUSDT,XAUUSDT,XRPUSDT,JUPUSDT,NVDAUSDT,SPCXUSDT,SUIUSDT,ARBUSDT,1000PEPEUSDT",
).split(",") if x.strip())
FAPI = "https://fapi.binance.com"
STATE = MarketState(SYMBOLS)
app = FastAPI(title="Binance Market Data", version="1.0.0")
_tasks: list[asyncio.Task] = []
# Último error por símbolo en el refresco de derivados (REST). Antes el fallo
# era un `continue` mudo: el símbolo salía como available=false sin motivo.
DERIV_ERRORS: dict[str, str] = {}


def _record_deriv_error(symbol: str, exc: BaseException) -> None:
    DERIV_ERRORS[symbol] = f"{type(exc).__name__}: {str(exc)[:120]}"


def _rest_json(path: str, timeout: float = 8.0):
    request = Request(FAPI + path, headers={"User-Agent": "market-data-bridge/1.0"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


async def _symbol_stream(symbol: str) -> None:
    streams = "/".join((
        f"{symbol.lower()}@depth20@100ms",
        f"{symbol.lower()}@trade",
        f"{symbol.lower()}@forceOrder",
    ))
    url = f"wss://fstream.binance.com/stream?streams={streams}"
    delay = 1.0
    while True:
        try:
            async with websockets.connect(url, ping_interval=20, ping_timeout=20, close_timeout=5) as ws:
                delay = 1.0
                async for raw in ws:
                    message = json.loads(raw)
                    event = message.get("data", message)
                    kind = event.get("e")
                    if kind == "depthUpdate":
                        STATE.set_depth(symbol, event.get("b", []), event.get("a", []), event.get("E"))
                    elif kind == "trade":
                        STATE.on_trade(symbol, event["p"], event["q"], event["m"], event.get("T"))
                    elif kind == "forceOrder":
                        order = event.get("o", {})
                        STATE.add_liquidation(symbol, {
                            "symbol": symbol,
                            "side": order.get("S"),
                            "price": order.get("ap") or order.get("p"),
                            "qty": order.get("q"),
                            "timestamp": float(order.get("T", event.get("E", 0))) / 1000.0,
                            "source": "binance_futures_force_order",
                        })
        except asyncio.CancelledError:
            raise
        except Exception:
            await asyncio.sleep(delay)
            delay = min(delay * 2.0, 30.0)


async def _mark_price_stream() -> None:
    """Funding + mark price en vivo via !markPrice@arr (WebSocket).
    Funciona incluso donde el REST de fapi esta bloqueado por region
    (HTTP 451, p. ej. us-central1): mismo host fstream que los streams
    de trade/depth. Alimenta set_derivatives con la misma forma que el
    refresco REST, de modo que /derivatives deja de depender de REST."""
    url = "wss://fstream.binance.com/ws/!markPrice@arr"
    delay = 1.0
    while True:
        try:
            async with websockets.connect(url, ping_interval=20, ping_timeout=20, close_timeout=5) as ws:
                delay = 1.0
                async for raw in ws:
                    event = json.loads(raw)
                    # !markPrice@arr en /ws/<stream> manda la LISTA directamente
                    items = event if isinstance(event, list) else event.get("data", event)
                    if isinstance(items, dict):
                        items = [items]
                    now = time.time()
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        symbol = item.get("s")
                        if symbol not in SYMBOLS:
                            continue
                        STATE.set_derivatives(symbol, {
                            "symbol": symbol,
                            "source": "binance_futures_ws_markprice",
                            "available": True,
                            "mark_price": _float(item.get("p")),
                            "funding_rate": _float(item.get("r")),
                            "next_funding_time": item.get("T"),
                        }, ts=now)
        except asyncio.CancelledError:
            raise
        except Exception:
            await asyncio.sleep(delay)
            delay = min(delay * 2.0, 30.0)


async def _refresh_derivatives() -> None:
    while True:
        for symbol in SYMBOLS:
            try:
                premium, interest, ratio = await asyncio.gather(
                    asyncio.to_thread(_rest_json, f"/fapi/v1/premiumIndex?symbol={symbol}"),
                    asyncio.to_thread(_rest_json, f"/fapi/v1/openInterest?symbol={symbol}"),
                    asyncio.to_thread(_rest_json, f"/futures/data/globalLongShortAccountRatio?symbol={symbol}&period=5m&limit=1"),
                    return_exceptions=True,
                )
                values = {"symbol": symbol, "source": "binance_futures_rest", "available": True}
                failures = [e for e in (premium, interest, ratio) if isinstance(e, Exception)]
                if failures:
                    _record_deriv_error(symbol, failures[0])
                if not isinstance(premium, Exception):
                    values["mark_price"] = _float(premium.get("markPrice"))
                    values["funding_rate"] = _float(premium.get("lastFundingRate"))
                    values["next_funding_time"] = premium.get("nextFundingTime")
                if not isinstance(interest, Exception):
                    values["open_interest"] = _float(interest.get("openInterest"))
                if not isinstance(ratio, Exception) and ratio:
                    values["long_short_ratio"] = _float(ratio[-1].get("longShortRatio"))
                    values["long_account_pct"] = _float(ratio[-1].get("longAccount"))
                    values["short_account_pct"] = _float(ratio[-1].get("shortAccount"))
                if len(values) > 3:
                    STATE.set_derivatives(symbol, values)
                    if not failures:
                        DERIV_ERRORS.pop(symbol, None)
            except Exception as exc:
                _record_deriv_error(symbol, exc)
                continue
            await asyncio.sleep(0.15)
        await asyncio.sleep(60)


def _float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@app.on_event("startup")
async def startup():
    _tasks.extend(asyncio.create_task(_symbol_stream(symbol)) for symbol in SYMBOLS)
    _tasks.append(asyncio.create_task(_refresh_derivatives()))
    _tasks.append(asyncio.create_task(_mark_price_stream()))


@app.on_event("shutdown")
async def shutdown():
    for task in _tasks:
        task.cancel()
    if _tasks:
        await asyncio.gather(*_tasks, return_exceptions=True)
    _tasks.clear()


@app.get("/health")
async def health():
    return {**STATE.health(), "derivatives_errors": dict(DERIV_ERRORS)}


@app.get("/symbols")
async def symbols():
    return {"source": "binance_futures", "symbols": list(SYMBOLS)}


@app.get("/dom")
async def dom_all():
    return {"source": "binance_futures", "dom": {symbol: STATE.dom(symbol) for symbol in SYMBOLS}}


@app.get("/dom/{symbol}")
async def dom_one(symbol: str):
    try:
        return STATE.dom(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/cvd")
async def cvd_all():
    return {"source": "binance_futures_trade", "cvd": {symbol: STATE.cvd(symbol) for symbol in SYMBOLS}}


@app.get("/cvd/{symbol}")
async def cvd_one(symbol: str):
    try:
        return STATE.cvd(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/derivatives")
async def derivatives_all():
    return {"source": "binance_futures_rest", "derivatives": {symbol: STATE.derivatives(symbol) for symbol in SYMBOLS}}


@app.get("/derivatives/{symbol}")
async def derivatives_one(symbol: str):
    try:
        return STATE.derivatives(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/liquidations")
async def liquidations(limit: int = 100):
    bounded = min(max(int(limit), 0), 1000)
    return {"source": "binance_futures_force_order", "liquidations": STATE.liquidations(bounded)}


@app.get("/indicators/{symbol}")
async def indicators_one(symbol: str):
    try:
        return STATE.indicators(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/indicators_all")
async def indicators_all():
    return {symbol: STATE.indicators(symbol) for symbol in SYMBOLS}


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
