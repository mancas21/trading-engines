"""In-memory Binance Futures market state with explicit provenance."""
from __future__ import annotations

import time
from collections import deque
from typing import Iterable


class MarketState:
    def __init__(self, symbols: Iterable[str], tape_size: int = 300):
        normalized = {str(s).upper() for s in symbols}
        if not normalized:
            raise ValueError("at least one symbol is required")
        self.symbols = normalized
        self._state = {
            symbol: {
                "depth": None,
                "depth_ts": None,
                "trades": deque(maxlen=tape_size),
                "delta_qty": 0.0,
                "delta_usd": 0.0,
                "buy_qty": 0.0,
                "sell_qty": 0.0,
                "last_price": None,
                "last_trade_ts": None,
                "bar_minute": None,
                "bar_buy": 0.0,
                "bar_sell": 0.0,
                "derivatives": None,
                "liquidations": deque(maxlen=100),
            }
            for symbol in normalized
        }

    def _get(self, symbol: str) -> dict:
        key = str(symbol).upper()
        if key not in self._state:
            raise ValueError(f"unknown Binance symbol: {key}")
        return self._state[key]

    def set_depth(self, symbol: str, bids: list, asks: list, ts_ms: int | None = None) -> None:
        state = self._get(symbol)
        bid_rows = [[float(p), float(q)] for p, q in bids]
        ask_rows = [[float(p), float(q)] for p, q in asks]
        if not bid_rows or not ask_rows:
            return
        state["depth"] = {"bids": bid_rows, "asks": ask_rows}
        state["depth_ts"] = float(ts_ms or time.time() * 1000) / 1000.0

    def on_trade(
        self,
        symbol: str,
        price: float,
        qty: float,
        buyer_is_maker: bool,
        ts_ms: int | None = None,
    ) -> None:
        state = self._get(symbol)
        price, qty = float(price), float(qty)
        if price <= 0 or qty < 0:
            raise ValueError("trade price must be positive and quantity non-negative")
        ts = float(ts_ms or time.time() * 1000) / 1000.0
        side = "sell" if buyer_is_maker else "buy"
        signed_qty = -qty if buyer_is_maker else qty
        state["delta_qty"] += signed_qty
        state["delta_usd"] += signed_qty * price
        state["buy_qty" if side == "buy" else "sell_qty"] += qty
        state["last_price"] = price
        state["last_trade_ts"] = ts
        minute = int(ts // 60)
        if state["bar_minute"] != minute:
            state["bar_minute"] = minute
            state["bar_buy"] = 0.0
            state["bar_sell"] = 0.0
        state["bar_buy" if side == "buy" else "bar_sell"] += qty
        state["trades"].append({"price": price, "qty": qty, "side": side, "ts": ts})

    def set_derivatives(self, symbol: str, values: dict, ts: float | None = None) -> None:
        state = self._get(symbol)
        state["derivatives"] = {**values, "timestamp": float(ts or time.time())}

    def add_liquidation(self, symbol: str, value: dict) -> None:
        self._get(symbol)["liquidations"].append(dict(value))

    def dom(self, symbol: str) -> dict:
        key = str(symbol).upper()
        state = self._get(key)
        depth = state["depth"]
        if not depth:
            return {"symbol": key, "source": "binance_futures", "available": False}
        bids, asks = depth["bids"], depth["asks"]
        bid_qty = sum(q for _, q in bids)
        ask_qty = sum(q for _, q in asks)
        total = bid_qty + ask_qty
        imbalance = (bid_qty - ask_qty) / total * 100.0 if total else None
        return {
            "symbol": key,
            "source": "binance_futures",
            "available": True,
            "timestamp": state["depth_ts"],
            "best_bid": bids[0][0],
            "best_ask": asks[0][0],
            "spread": asks[0][0] - bids[0][0],
            "bid_qty": bid_qty,
            "ask_qty": ask_qty,
            "imbalance_pct": imbalance,
            "bids": bids,
            "asks": asks,
        }

    def cvd(self, symbol: str) -> dict:
        key = str(symbol).upper()
        state = self._get(key)
        return {
            "symbol": key,
            "source": "binance_futures_trade",
            "available": state["last_trade_ts"] is not None,
            "timestamp": state["last_trade_ts"],
            "last_price": state["last_price"],
            "buy_qty": state["buy_qty"],
            "sell_qty": state["sell_qty"],
            "delta_qty": state["delta_qty"],
            "delta_usd": state["delta_usd"],
            "bar_delta_qty": state["bar_buy"] - state["bar_sell"],
            "trades": list(state["trades"]),
        }

    def derivatives(self, symbol: str) -> dict:
        key = str(symbol).upper()
        state = self._get(key)
        return state["derivatives"] or {
            "symbol": key, "source": "binance_futures_rest", "available": False
        }

    def liquidations(self, limit: int = 100) -> list[dict]:
        rows = []
        for state in self._state.values():
            rows.extend(state["liquidations"])
        rows.sort(key=lambda row: float(row.get("timestamp") or 0), reverse=True)
        return rows[:max(0, int(limit))]

    def indicators(self, symbol: str) -> dict:
        key = str(symbol).upper()
        cvd = self.cvd(key)
        dom = self.dom(key)
        deriv = self.derivatives(key)
        return {
            "schema_version": 1,
            "source": "binance_futures",
            "ticker": key,
            "timestamp": int(time.time() * 1000),
            "price": {"last": cvd["last_price"]},
            "delta": cvd["bar_delta_qty"],
            "cvd": cvd,
            "dom": dom,
            "derivatives": deriv,
            "available": cvd["available"] or dom["available"],
        }

    def health(self, max_age_s: float = 30.0) -> dict:
        now = time.time()
        symbols = {}
        for key, state in self._state.items():
            trade_age = now - state["last_trade_ts"] if state["last_trade_ts"] else None
            depth_age = now - state["depth_ts"] if state["depth_ts"] else None
            symbols[key] = {
                "trade_age_s": trade_age,
                "depth_age_s": depth_age,
                "trades_live": trade_age is not None and trade_age <= max_age_s,
                "depth_live": depth_age is not None and depth_age <= max_age_s,
            }
        return {
            "service": "binance-market-data",
            "source": "binance_futures",
            "symbols": symbols,
            "live_symbols": sum(1 for s in symbols.values() if s["trades_live"] or s["depth_live"]),
            "total_symbols": len(symbols),
        }
