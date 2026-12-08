"""In-memory Binance Futures market state with explicit provenance."""
from __future__ import annotations

import math
import time
from collections import deque
from typing import Iterable


class MarketState:
    def __init__(self, symbols: Iterable[str], tape_size: int = 20000,
                 tape_window_s: float = 3600.0, imbalance_tau_s: float = 10.0):
        normalized = {str(s).upper() for s in symbols}
        if not normalized:
            raise ValueError("at least one symbol is required")
        self.symbols = normalized
        self._tape_window_s = float(tape_window_s)
        self._imbalance_tau_s = float(imbalance_tau_s)
        self._state = {
            symbol: {
                "depth": None,
                "depth_ts": None,
                "imbalance_ema_pct": None,
                "imbalance_ema_ts": None,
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
        ts = float(ts_ms or time.time() * 1000) / 1000.0
        state["depth"] = {"bids": bid_rows, "asks": ask_rows}
        state["depth_ts"] = ts
        # EMA of the top-20 imbalance, updated on every depth event (~100 ms).
        # Time-constant tau smooths the single-snapshot noise the audit flagged.
        bid_qty = sum(q for _, q in bid_rows)
        ask_qty = sum(q for _, q in ask_rows)
        total = bid_qty + ask_qty
        if total:
            instant = (bid_qty - ask_qty) / total * 100.0
            prev_ts = state["imbalance_ema_ts"]
            if state["imbalance_ema_pct"] is None or prev_ts is None:
                state["imbalance_ema_pct"] = instant
            else:
                dt = max(0.0, ts - prev_ts)
                alpha = 1.0 - math.exp(-dt / self._imbalance_tau_s) if dt else 0.0
                state["imbalance_ema_pct"] = (
                    instant * alpha + state["imbalance_ema_pct"] * (1.0 - alpha))
            state["imbalance_ema_ts"] = ts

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
            "imbalance_ema_pct": state["imbalance_ema_pct"],
            "imbalance_ema_tau_s": self._imbalance_tau_s,
            "bids": bids,
            "asks": asks,
        }

    def _window_stats(self, state: dict) -> dict:
        """Aggregates over the last tape_window_s of tape (wall-clock), or None if empty.

        Full scan (no early break): the WS tape is chronological, but a late
        redelivery must not silently truncate the window."""
        cutoff = time.time() - self._tape_window_s
        buy_qty = sell_qty = delta_usd = 0.0
        n = 0
        for t in state["trades"]:
            if t["ts"] < cutoff:
                continue
            if t["side"] == "buy":
                buy_qty += t["qty"]
            else:
                sell_qty += t["qty"]
            delta_usd += t["qty"] * t["price"] * (1.0 if t["side"] == "buy" else -1.0)
            n += 1
        total = buy_qty + sell_qty
        # El deque tiene tope (tape_size). En un simbolo muy activo la cinta
        # retenida no llega a cubrir la ventana: antes se reportaba window_s
        # como si siempre fuera 1 h. Ahora se declara la cobertura real.
        trades = state["trades"]
        oldest = trades[0]["ts"] if trades else None
        now = time.time()
        covered = (now - max(cutoff, oldest)) if oldest is not None else 0.0
        truncated = (trades.maxlen is not None and len(trades) == trades.maxlen
                     and oldest is not None and oldest > cutoff)
        return {
            "window_s": self._tape_window_s,
            "window_covered_s": round(max(0.0, covered), 1),
            "window_truncated": truncated,
            "trades_window": n,
            "delta_usd_window": delta_usd if n else None,
            "buy_pct_window": (100.0 * buy_qty / total) if total else None,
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
            **self._window_stats(state),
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
