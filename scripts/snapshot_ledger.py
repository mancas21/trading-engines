"""Append-only snapshot ledger for the hourly market measurement.

CHARTER: this is a read-only MEASUREMENT (PLAN.md §4). It records what the
retained sources said at a moment in time; it computes no signal, no score,
no direction. Every field is either measured or NULL — a missing source is
declared (NULL + sources note), never imputed.

Schema (data/snapshots.db, SQLite):
  cycles(cycle_id PK, ts, mcap_usd, mcap_chg_24h, btc_dom_pct,
         liq_events, liq_long_usd, liq_short_usd, sources_json)
  snapshots(cycle_id, symbol, ts, price, tape_delta_usd, tape_buy_pct,
            tape_trades, dom_imbalance_pct, dom_spread_bps, funding_8h,
            oi_usd, long_short_ratio, flow_median, flow_divergence,
            basis_dispersion_bps, PRIMARY KEY(cycle_id, symbol))

Rows are only ever INSERTed. Nothing updates or deletes.

Usage:
  python scripts/snapshot_ledger.py record          # one cycle (used by the hourly loop)
  python scripts/snapshot_ledger.py --last 2        # compare the last two cycles
"""
from __future__ import annotations

import json
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_DB = ROOT / "data" / "snapshots.db"
BRIDGE = "http://127.0.0.1:8000"
SCANNER = "http://127.0.0.1:8090"


def _get(url: str, timeout: float = 15.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:                                   # noqa: BLE001
        return None


def _pair_to_symbol(pair: str) -> str:
    return pair.replace("/", "").upper() + "USDT" if not pair.upper().endswith("USDT") else pair.upper()


def collect() -> dict:
    """Pull every retained source. Absent source -> None (declared, not imputed)."""
    import time as _time
    global now_time
    now_time = _time.time()
    dom = _get(f"{BRIDGE}/dom") or {}
    cvd = _get(f"{BRIDGE}/cvd") or {}
    der = _get(f"{BRIDGE}/derivatives") or {}
    liq = (_get(f"{BRIDGE}/liquidations?limit=200") or {}).get("liquidations") or []
    rank_raw = _get(f"{SCANNER}/rank")
    rank = rank_raw.get("rank") if isinstance(rank_raw, dict) else rank_raw
    if not isinstance(rank, list):
        rank = []
    glob = (_get("https://api.coingecko.com/api/v3/global") or {}).get("data") or {}

    dom_map = dom.get("dom") if isinstance(dom, dict) else None
    cvd_map = cvd.get("cvd") if isinstance(cvd, dict) else None
    der_map = der.get("derivatives") if isinstance(der, dict) else None
    if isinstance(der_map, dict):
        # funding/OI llegan por fapi REST; si el refresh está caído (p. ej. 451),
        # el valor rancio se DECLARA ausente en vez de registrarse como actual.
        stale = [s for s, v in der_map.items()
                 if isinstance(v, dict) and v.get("timestamp")
                 and time.time() - v["timestamp"] > 600.0]
        for s in stale:
            der_map[s] = None
        der_map_stale = bool(stale)
    else:
        der_map_stale = True

    scanner_by_symbol: dict[str, dict] = {}
    if isinstance(rank, list):
        for row in rank:
            if isinstance(row, dict) and row.get("pair"):
                scanner_by_symbol[_pair_to_symbol(row["pair"])] = row

    symbols = sorted(set(cvd_map or {}) | set(der_map or {}))
    rows = []
    for sym in symbols:
        c = (cvd_map or {}).get(sym) or {}
        d = (dom_map or {}).get(sym) or {}
        v = (der_map or {}).get(sym) or {}
        sc = scanner_by_symbol.get(sym) or {}
        # staleness guard: fapi REST can die (p.ej. HTTP 451) mientras el bridge
        # sigue sirviendo el último valor; si el timestamp es viejo se DECLARA
        # ausente en vez de grabar datos rancios como actuales.
        deriv_stale = (v.get("timestamp") is not None
                       and now_time - float(v["timestamp"]) > 600.0)
        tot = (c.get("buy_qty") or 0.0) + (c.get("sell_qty") or 0.0)
        rows.append({
            "symbol": sym,
            "price": c.get("last_price"),
            "tape_delta_usd": c.get("delta_usd"),
            "tape_buy_pct": (100.0 * c.get("buy_qty") / tot) if (tot and c.get("buy_qty") is not None) else None,
            "tape_trades": len(c.get("trades") or []),
            "dom_imbalance_pct": d.get("imbalance_pct"),
            "dom_imbalance_ema_pct": d.get("imbalance_ema_pct"),
            "dom_spread_bps": (10000.0 * d.get("spread") / d.get("best_ask"))
                              if (d.get("spread") is not None and d.get("best_ask")) else None,
            "funding_8h": None if deriv_stale else v.get("funding_rate"),
            "oi_usd": None if (deriv_stale or v.get("open_interest") is None
                               or v.get("mark_price") is None)
                      else (v.get("open_interest") * v.get("mark_price")),
            "long_short_ratio": None if deriv_stale else v.get("long_short_ratio"),
            "tape_delta_usd_window": c.get("delta_usd_window"),
            "tape_buy_pct_window": c.get("buy_pct_window"),
            "trades_window": c.get("trades_window"),
            "flow_median": sc.get("flow_median"),
            "flow_divergence": sc.get("flow_divergence"),
            "basis_dispersion_bps": sc.get("basis_dispersion_bps"),
        })

    liq_long_usd = sum((l.get("qty") or 0) * (l.get("price") or 0)
                       for l in liq if str(l.get("side", "")).upper() == "SELL")
    liq_short_usd = sum((l.get("qty") or 0) * (l.get("price") or 0)
                        for l in liq if str(l.get("side", "")).upper() == "BUY")

    sources = {
        "bridge_dom": dom_map is not None,
        "bridge_cvd": cvd_map is not None,
        "bridge_derivatives": der_map is not None and not der_map_stale,
        "liquidations": liq is not None,
        "scanner_rank": isinstance(rank, list),
        "coingecko_global": bool(glob),
    }
    market = {
        "mcap_usd": ((glob.get("total_market_cap") or {}).get("usd")),
        "mcap_chg_24h": glob.get("market_cap_change_percentage_24h_usd"),
        "btc_dom_pct": (glob.get("market_cap_percentage") or {}).get("btc"),
        "liq_events": len(liq),
        "liq_long_usd": liq_long_usd,
        "liq_short_usd": liq_short_usd,
        "sources": sources,
    }
    return {"market": market, "rows": rows}


_SCHEMA = """
CREATE TABLE IF NOT EXISTS cycles (
  cycle_id   INTEGER PRIMARY KEY AUTOINCREMENT,
  ts         REAL NOT NULL,
  mcap_usd   REAL, mcap_chg_24h REAL, btc_dom_pct REAL,
  liq_events INTEGER, liq_long_usd REAL, liq_short_usd REAL,
  sources_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
  cycle_id INTEGER NOT NULL REFERENCES cycles(cycle_id),
  symbol   TEXT NOT NULL,
  ts       REAL NOT NULL,
  price REAL, tape_delta_usd REAL, tape_buy_pct REAL, tape_trades INTEGER,
  dom_imbalance_pct REAL, dom_imbalance_ema_pct REAL, dom_spread_bps REAL,
  funding_8h REAL, oi_usd REAL, long_short_ratio REAL,
  tape_delta_usd_window REAL, tape_buy_pct_window REAL, trades_window REAL,
  flow_median REAL, flow_divergence REAL, basis_dispersion_bps REAL,
  PRIMARY KEY (cycle_id, symbol)
);
CREATE INDEX IF NOT EXISTS idx_snap_symbol_ts ON snapshots(symbol, ts);
"""

_COLS = ("price", "tape_delta_usd", "tape_buy_pct", "tape_trades", "dom_imbalance_pct",
         "dom_imbalance_ema_pct", "dom_spread_bps", "funding_8h", "oi_usd", "long_short_ratio",
         "tape_delta_usd_window", "tape_buy_pct_window", "trades_window",
         "flow_median", "flow_divergence", "basis_dispersion_bps")


def record(db_path: Path = DEFAULT_DB, min_spacing_s: float = 3300.0, force: bool = False) -> int | None:
    data = collect()
    now = time.time()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(_SCHEMA)
        # additive migration: new columns on an existing ledger (NULL for old rows)
        existing = {r[1] for r in con.execute("PRAGMA table_info(snapshots)")}
        for col in _COLS:
            if col not in existing:
                con.execute(f"ALTER TABLE snapshots ADD COLUMN {col} REAL")
        if not force:
            last_ts = con.execute("SELECT MAX(ts) FROM cycles").fetchone()[0]
            if last_ts is not None and now - last_ts < min_spacing_s:
                print(f"ciclo OMITIDO: el último es de hace {now - last_ts:,.0f}s "
                      "(< espaciado mínimo); --force para grabar igual")
                return None
        cur = con.execute(
            "INSERT INTO cycles (ts, mcap_usd, mcap_chg_24h, btc_dom_pct, liq_events,"
            " liq_long_usd, liq_short_usd, sources_json) VALUES (?,?,?,?,?,?,?,?)",
            (now, data["market"]["mcap_usd"], data["market"]["mcap_chg_24h"],
             data["market"]["btc_dom_pct"], data["market"]["liq_events"],
             data["market"]["liq_long_usd"], data["market"]["liq_short_usd"],
             json.dumps(data["market"]["sources"])))
        cycle_id = cur.lastrowid
        con.executemany(
            f"INSERT OR REPLACE INTO snapshots (cycle_id, symbol, ts, {', '.join(_COLS)}) "
            f"VALUES ({cycle_id}, ?, {now}, {', '.join('?' * len(_COLS))})",
            [[r["symbol"]] + [r.get(c) for c in _COLS] for r in data["rows"]])
        con.commit()
    finally:
        con.close()
    missing = [k for k, ok in data["market"]["sources"].items() if not ok]
    print(f"cycle {cycle_id} recorded: {len(data['rows'])} symbols"
          + (f" | ABSENT: {','.join(missing)}" if missing else " | all sources ok"))
    return cycle_id


def report(db_path: Path = DEFAULT_DB, last: int = 2) -> str:
    con = sqlite3.connect(db_path)
    try:
        cycles = con.execute("SELECT cycle_id, ts, sources_json FROM cycles ORDER BY cycle_id DESC LIMIT ?",
                             (last,)).fetchall()[::-1]
        if len(cycles) < 2:
            return "menos de 2 ciclos grabados; nada que comparar"
        (id_a, ts_a, src_a), (id_b, ts_b, _) = cycles[-2], cycles[-1]
        rows_a = {r[0]: r[1:] for r in con.execute(
            f"SELECT symbol, {', '.join(_COLS)} FROM snapshots WHERE cycle_id=?", (id_a,)).fetchall()}
        rows_b = {r[0]: r[1:] for r in con.execute(
            f"SELECT symbol, {', '.join(_COLS)} FROM snapshots WHERE cycle_id=?", (id_b,)).fetchall()}
    finally:
        con.close()
    out = [f"ciclo {id_a} -> {id_b}  (dt {ts_b - ts_a:,.0f}s)"]
    hdr = ["symbol", "d_tapeΔ", "d_buy%", "d_dom%", "d_fund8h", "d_OI%", "d_L/S", "d_flow"]
    out.append("  " + " | ".join(f"{h:>9}" for h in hdr))
    for sym in sorted(set(rows_a) | set(rows_b)):
        a, b = rows_a.get(sym), rows_b.get(sym)
        if a is None or b is None:
            out.append(f"  {sym:<12} presente solo en un ciclo")
            continue
        def d(i, pct=False):
            va, vb = a[i], b[i]
            if va is None or vb is None:
                return "n/a"
            diff = vb - va
            if pct and va:
                diff = 100.0 * (vb - va) / abs(va)
            return f"{diff:+.3f}" if abs(diff) < 1 else f"{diff:+,.0f}"
        i = {c: k for k, c in enumerate(_COLS)}
        out.append("  " + f"{sym:<12} " + " | ".join([
            f"{d(i['tape_delta_usd']):>9}", f"{d(i['tape_buy_pct']):>9}",
            f"{d(i['dom_imbalance_pct']):>9}", f"{d(i['funding_8h']):>9}",
            f"{d(i['oi_usd'], pct=True):>9}", f"{d(i['long_short_ratio']):>9}",
            f"{d(i['flow_median']):>9}"]))
    missing = [k for k, ok in json.loads(src_a).items() if not ok]
    if missing:
        out.append(f"  fuentes ausentes en ciclo {id_a}: {', '.join(missing)}")
    return "\n".join(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args and args[0] == "record":
        record(force="--force" in sys.argv)
        raise SystemExit(0)
    n = 2
    if "--last" in sys.argv:
        n = int(sys.argv[sys.argv.index("--last") + 1])
    print(report(last=n))
