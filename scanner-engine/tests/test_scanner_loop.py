"""Tests for the scanner loop and its health surface (colector puro).

El scanner ya no evalua reglas: poll -> features -> record, sin score ni
direccion. Estas pruebas fijan ese contrato — el ledger es una medicion
cruda, no una senal.

Run:  python -m pytest scanner-engine/tests/test_scanner_loop.py -v
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scanner as SC
from features import CrossVenueFeatures
from types_ import Book


def _book():
    return Book(bid=100.0, bids=[(100.0, 1.0)], asks=[(100.1, 1.0)])


def _four_venue_scanner(pairs, **kw):
    kw.setdefault("db_path", ":memory:")
    sc = SC.Scanner(pairs=pairs, **kw)
    sc.inject_fetchers({
        v: (lambda p: (_book(), None))
        for v in ("binance", "okx", "kraken", "bybit")
    })
    return sc


# ── one cycle: poll -> features -> record ───────────────────────────────────

def test_cycle_produces_features_per_configured_pair():
    sc = _four_venue_scanner(["ETH/USD", "SOL/USD"])
    sc.run_cycle()

    assert set(sc.features) == {"ETH/USD", "SOL/USD"}
    for feat in sc.features.values():
        assert feat.n_venues == 4


def test_venue_fetcher_receives_the_pair_and_returns_book_and_tape():
    """Adapters return (book, tape|None); the loop must combine both."""
    seen = []

    def fetcher(pair):
        seen.append(pair)
        return (Book(bid=1.0, bids=[(1.0, 1.0)], asks=[(1.01, 1.0)]),
                {"delta_ratio": 0.6, "coverage_s": 50.0, "n_trades": 40})

    sc = SC.Scanner(pairs=["SUI/USD"], db_path=":memory:")
    sc.inject_fetchers({v: fetcher for v in ("binance", "okx", "kraken", "bybit")})
    sc.run_cycle()

    assert "SUI/USD" in seen
    assert sc.features["SUI/USD"].n_venues == 4


def test_a_failing_venue_does_not_abort_the_cycle():
    """Kraken raising must not stop ETH from getting features."""
    def ok(pair):
        return (_book(), None)

    def boom(pair):
        raise RuntimeError("venue exploded")

    sc = SC.Scanner(pairs=["ETH/USD"], db_path=":memory:")
    sc.inject_fetchers({"binance": ok, "okx": ok, "bybit": ok, "kraken": boom})
    sc.run_cycle()

    assert sc.features["ETH/USD"].n_venues == 3


def test_cycle_counts_increment():
    sc = _four_venue_scanner(["ETH/USD"])
    sc.run_cycle()
    sc.run_cycle()
    assert sc.cycles == 2


# ── recorder integration ───────────────────────────────────────────────────

def test_every_recorded_row_is_a_raw_measurement():
    """DOCTRINA (2026-11-28). Sin reglas, ninguna fila lleva direccion, score
    ni candidatura: el ledger es una medicion del mercado, no una senal."""
    sc = _four_venue_scanner(["ETH/USD"])
    sc.run_cycle()

    rows = sc.db.execute(
        "SELECT direction, score, candidate FROM verdicts").fetchall()
    assert len(rows) == 1
    assert all(r == (0, 0, 0) for r in rows), \
        "el colector no puede grabar senales"


def test_records_carry_venues_live_and_empty_rule_lists():
    sc = _four_venue_scanner(["ETH/USD"])
    sc.run_cycle()

    vl, met, unev = sc.db.execute(
        "SELECT venues_live, rules_met, rules_unevaluable FROM verdicts").fetchone()
    assert vl == 4
    assert json.loads(met) == []
    assert json.loads(unev) == []


def test_horizon_bars_is_derived_from_the_pair_bar_not_global(tmp_path):
    """A 1m pair and a 5m pair must carry different horizons, or forward
    returns across them are not comparable."""
    sc = _four_venue_scanner(["ETH/USD", "SPCX/USD"], db_path=str(tmp_path / "s.db"))
    sc.run_cycle()

    rows = dict(sc.db.execute("SELECT pair, horizon_bars FROM verdicts").fetchall())
    # Wall-clock horizon is constant at 5 minutes:
    #   1m pair -> 5 bars =  5 min
    #   5m pair -> 1 bar  =  5 min
    assert rows["ETH/USD"] == 5
    assert rows["SPCX/USD"] == 1


# ── health payload ─────────────────────────────────────────────────────────

def test_health_reports_cycles_and_coverage():
    sc = _four_venue_scanner(["ETH/USD", "SPCX/USD"])
    sc.inject_fetchers({
        "binance": lambda p: (_book(), None),
        "okx": lambda p: (_book(), None),
        "bybit": lambda p: (_book(), None),
        "kraken": lambda p: (_ for _ in ()).throw(RuntimeError("EQuery:Unknown asset pair")),
    })
    sc.run_cycle()

    h = sc.health()
    assert h["cycles"] == 1
    assert h["max_age_s"] > 0
    # SPCX is not on Kraken; that is a fact, not an outage
    assert "coverage" in h
    assert h["coverage"]["SPCX/USD"]["min_venues"] == 3


def test_health_has_no_rule_machinery():
    """DOCTRINA (2026-11-28). La superficie de salud no puede volver a exponer
    maquinaria de reglas: si alguien reintroduce reglas, este test cae."""
    sc = _four_venue_scanner(["ETH/USD"])
    sc.run_cycle()
    h = sc.health()
    for forbidden in ("audited_rules", "retired_rules", "rules"):
        assert forbidden not in h


def test_health_names_a_frozen_venue_with_its_age():
    sc = _four_venue_scanner(["ETH/USD"], max_age_s=300.0)
    sc.run_cycle()
    # age one venue past the freshness window
    key = next(iter(sc.poller._snapshots))
    sc.poller._snapshots[key] = dict(sc.poller._snapshots[key], ts=time.time() - 500)

    h = sc.health()
    assert h["frozen_venues"], "a stale venue must be named"


def test_health_includes_recorder_counts():
    sc = _four_venue_scanner(["ETH/USD"])
    sc.run_cycle()
    h = sc.health()
    assert h["recorder"]["rows_total"] == 1


# ── ranking (raw) ──────────────────────────────────────────────────────────

def _feat(n_venues=4, flow_median=None):
    return CrossVenueFeatures(n_venues=n_venues, flow_median=flow_median,
                              basis_dispersion_bps=None)


def test_rank_orders_by_live_evidence_not_features():
    """Sin score que rankear, /rank es evidencia cruda: mas venues vivos
    primero, empate alfabetico."""
    sc = SC.Scanner(pairs=["A/USD", "B/USD", "C/USD"], db_path=":memory:")
    sc.features = {"A/USD": _feat(4), "B/USD": _feat(4), "C/USD": _feat(2)}
    ranked = sc.rank()
    pairs = [r["pair"] for r in ranked]
    assert pairs == ["A/USD", "B/USD", "C/USD"]
    assert ranked[0]["n_venues"] == 4
    assert ranked[-1]["n_venues"] == 2


def test_rank_excludes_pairs_without_live_evidence():
    sc = SC.Scanner(pairs=["A/USD", "B/USD"], db_path=":memory:")
    sc.features = {"A/USD": _feat(4), "B/USD": _feat(0)}
    ranked = sc.rank()
    pairs = [r["pair"] for r in ranked]
    assert pairs == ["A/USD"]


def test_rank_carries_raw_flow_numbers():
    sc = SC.Scanner(pairs=["A/USD"], db_path=":memory:")
    sc.features = {"A/USD": _feat(4, flow_median=0.61)}
    r = sc.rank()[0]
    assert r["flow_median"] == 0.61
    assert "score" not in r and "direction" not in r and "met" not in r


# ── loop control ───────────────────────────────────────────────────────────

def test_max_cycles_bounds_the_loop_for_testing():
    sc = _four_venue_scanner(["ETH/USD"], max_cycles=3)
    sc.run_forever(poll_interval_s=0.0)
    assert sc.cycles == 3


def test_horizon_holds_wall_clock_constant_across_bar_sizes():
    """5 bars of 1m is 5 minutes; 1 bar of 5m is 5 minutes. A fixed BAR count
    would make the 5m pairs a 5x longer horizon and their forward returns
    non-comparable with the 1m pairs."""
    assert SC.horizon_for("ETH/USD") == 5       # 1m bar
    assert SC.horizon_for("SPCX/USD") == 1      # 5m bar
    assert SC.HORIZON_MINUTES == 5.0


def test_clean_exit_does_not_look_like_a_crash():
    """The supervisor must be able to tell a clean stop from a failure, or it
    will relaunch a scanner that was deliberately stopped."""
    sc = _four_venue_scanner(["ETH/USD"], max_cycles=1)
    sc.run_forever(poll_interval_s=0.0)
    assert sc.stopped_cleanly is True
