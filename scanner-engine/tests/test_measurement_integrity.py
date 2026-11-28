"""Measurement-integrity regressions.

Every test here pins a defect that was MEASURED on the running engine and then
fixed. They are grouped in one file because they share a single claim: a number
this engine reports is only as good as the measurement that produced it.

The defects, in the order they were found:

  1. The recorded fill was a depth-weighted mid across all venues while the
     exit was a single venue's close. On XAU that made a 30bps OKX-vs-Binance
     gold basis look like a -30bps loss on 599 of 599 rows, and the auditor
     read it as the only significant loser in the book.

  2. Overlapping rows were counted as independent evidence. The loop polls
     ~12s against a 5-minute horizon, so ~25 rows share one price move and
     |t| is inflated by about sqrt(25).

  3. Expectancy was quoted gross. Pooled gross mean was -0.90bps against a
     ~11bps round trip.

  4. No multiple-comparison correction across ~20 simultaneously graded cells.

  5. Rules 1, 2 and 3 could never reach MET, so the engine shipped four rules
     and could measure one.

  6. Declared thresholds that no code path read.

Run:  python -m pytest tests/test_measurement_integrity.py -v
"""
import json
import math
import pathlib
import random
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import expectancy as E
import features as F
import recorder as RC
import scanner as SC
from types_ import Book


def _db(tmp_path, name="s.db"):
    return RC.open_db(str(tmp_path / name))


def _resolve(db, ids, vals):
    for rid, v in zip(ids, vals):
        RC.resolve(db, ids=[rid], return_by_pair={"A/USD": v})


def _series(n, mean, sd, rho=0.0, seed=3):
    """AR(1) draws with a given lag-1 autocorrelation, recentred on `mean`."""
    rng = random.Random(seed)
    out, prev = [], 0.0
    for _ in range(n):
        prev = rho * prev + math.sqrt(max(0.0, 1 - rho * rho)) * rng.gauss(0.0, sd)
        out.append(mean + prev)
    shift = mean - sum(out) / len(out)
    return [v + shift for v in out]


def _load(db, vals, *, direction=1, pair="A/USD", rule="4", basis_ok=True,
          spread_bps=1.0, ts0=None):
    import time as _t
    ts0 = ts0 if ts0 is not None else _t.time()
    ids = [RC.record_verdict(db, pair=pair, ts=ts0 + i, direction=direction,
                             forward_return=None, horizon_bars=5,
                             fill_price=100.0, venues_live=4,
                             rules_met=[rule], rules_unevaluable=[],
                             candidate=True, ref_venue="binance",
                             fill_spread_bps=spread_bps, price_basis_ok=basis_ok)
           for i in range(len(vals))]
    _resolve(db, ids, vals)
    return ids


# ── 1. the fill venue must be the exit venue ────────────────────────────────

def test_fill_is_the_reference_venue_mid_not_a_depth_weighted_cross_venue_blend(tmp_path):
    """THE XAU DEFECT.

    OKX quotes ~287,000 units of XAU depth against Binance's ~7, so a
    depth-weighted mid was 99.99% the OKX price. The exit was Binance's close.
    The recorded "forward return" was therefore the OKX-Binance gold basis,
    sign-flipped, and it produced the engine's only significant loser.

    The fill must now be ONE venue's mid, and the row must say which one.
    """
    # OKX trades 100 points away from Binance and carries 100000x the depth.
    okx = Book(bid=300.0, bids=[(300.0, 100000.0)], asks=[(300.2, 100000.0)])
    binance = Book(bid=100.0, bids=[(100.0, 1.0)], asks=[(100.1, 1.0)])
    others = Book(bid=100.0, bids=[(100.0, 1.0)], asks=[(100.1, 1.0)])

    sc = SC.Scanner(pairs=["ETH/USD"], db_path=str(tmp_path / "s.db"))
    sc.inject_fetchers({
        "binance": lambda p: (binance, None),
        "okx": lambda p: (okx, None),
        "kraken": lambda p: (others, None),
        "bybit": lambda p: (others, None),
    })
    sc.run_cycle()

    price, venue, spread = sc.db.execute(
        "SELECT fill_price, ref_venue, fill_spread_bps FROM verdicts").fetchone()
    assert venue == "binance", "the fill must be attributed to one venue"
    assert abs(price - binance.mid) < 1e-9, (
        f"fill {price} is not Binance's mid {binance.mid}; a depth-weighted "
        f"blend would have been pulled to OKX's 300.1")
    assert abs(spread - binance.spread_bps) < 1e-9
    # the blended value we must NOT be recording
    assert price < 150.0


def test_the_resolver_scores_the_exit_on_the_same_venue_it_filled_from(tmp_path):
    """If the exit could fall back to another venue, the mismatch would return
    the first time the reference venue hiccups."""
    sc = SC.Scanner(pairs=["ETH/USD"], db_path=":memory:")
    sc._install_bar_fetchers()
    calls = []

    def bn(pair, bar, at_ms):
        calls.append("binance")
        return {"close": 100.0, "close_ms": at_ms}

    sc._bar_fetch = {"binance": bn, "okx": lambda *a: calls.append("okx"),
                     "kraken": lambda *a: calls.append("kraken"),
                     "bybit": lambda *a: calls.append("bybit")}
    bar = sc._fetch_horizon_bar("ETH/USD", int(1e12))
    assert calls == ["binance"], f"exit fetched from {calls}, not the fill venue"
    assert bar is not None


def test_a_pair_whose_reference_venue_is_absent_is_not_filled_from_another(tmp_path):
    """Losing the measurement beats measuring the wrong thing."""
    sc = SC.Scanner(pairs=["ETH/USD"], db_path=":memory:")
    sc._install_bar_fetchers()
    called = []
    sc._bar_fetch = {"okx": lambda *a: called.append("okx"),
                     "bybit": lambda *a: called.append("bybit"),
                     "kraken": lambda *a: called.append("kraken"),
                     "binance": lambda *a: (_ for _ in ()).throw(RuntimeError("down"))}
    assert sc._fetch_horizon_bar("ETH/USD", int(1e12)) is None
    assert called == [], "must not fall back to another venue's close"


# ── 2. rows measured on an unknown basis never enter the math ───────────────

def test_rows_with_an_untrustworthy_price_basis_are_excluded(tmp_path):
    """Pre-fix rows filled on one basis and scored on another. They are kept,
    not deleted, and excluded from expectancy — exactly like direction=0."""
    db = _db(tmp_path)
    _load(db, _series(200, 0.0005, 0.002), basis_ok=False)
    assert E.audit(db)["verdict"] == "INSUFFICIENT DATA"
    assert E.by_rule(db) == {}
    assert RC.counts(db)["rows_bad_price_basis"] == 200
    assert RC.counts(db)["rows_total"] == 200, "rows are retained, not destroyed"


def test_migrating_an_old_database_marks_its_rows_as_bad_basis(tmp_path):
    """A database that predates the fill/exit fix must not silently re-enter
    the math with the new columns defaulted to trustworthy."""
    path = tmp_path / "legacy.db"
    legacy = sqlite3.connect(str(path))
    legacy.execute("""CREATE TABLE verdicts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, pair TEXT NOT NULL,
        direction INTEGER NOT NULL, venues_live INTEGER NOT NULL,
        rules_met TEXT NOT NULL, rules_unevaluable TEXT NOT NULL,
        score INTEGER NOT NULL DEFAULT 0, horizon_bars INTEGER NOT NULL,
        fill_price REAL, forward_return REAL, resolved INTEGER NOT NULL DEFAULT 0,
        bar_closed INTEGER NOT NULL DEFAULT 1)""")
    legacy.execute("INSERT INTO verdicts (ts,pair,direction,venues_live,rules_met,"
                   "rules_unevaluable,horizon_bars,fill_price,forward_return,resolved)"
                   " VALUES (1.0,'ETH/USD',1,4,'[\"4\"]','[]',5,100.0,0.01,1)")
    legacy.commit()
    legacy.close()

    db = RC.open_db(str(path))
    assert RC.counts(db)["rows_bad_price_basis"] == 1
    assert db.execute("SELECT price_basis_ok FROM verdicts").fetchone()[0] == 0
    assert E.audit(db)["verdict"] == "INSUFFICIENT DATA"


def test_a_row_without_a_recorded_fill_venue_is_never_auditable(tmp_path):
    """ROLLING-UPGRADE HAZARD.

    `price_basis_ok` has a DEFAULT of 1. A scanner.py still running in memory
    from before the fix inserts rows that claim a trustworthy price basis while
    recording no venue at all, and they sailed straight into the expectancy math
    — nine phantom "auditable" rows were observed this way during the upgrade.

    The gate must therefore be derived from the EVIDENCE (a venue was recorded),
    not merely from the writer's assertion.
    """
    db = _db(tmp_path)
    rid = RC.record_verdict(db, pair="A/USD", ts=1.0, direction=1,
                           forward_return=None, horizon_bars=5,
                           fill_price=100.0, venues_live=4,
                           rules_met=["4"], rules_unevaluable=[],
                           candidate=True)
    # simulate the pre-fix writer: it never set ref_venue
    assert db.execute("SELECT ref_venue FROM verdicts WHERE id=?",
                      (rid,)).fetchone()[0] is None
    assert db.execute("SELECT price_basis_ok FROM verdicts WHERE id=?",
                      (rid,)).fetchone()[0] == 1, "the DEFAULT claims soundness"
    RC.resolve(db, ids=[rid], return_by_pair={"A/USD": 0.01})

    assert RC.counts(db)["rows_auditable"] == 0, (
        "a row with no recorded fill venue cannot have a trustworthy basis")
    assert RC.counts(db)["rows_bad_price_basis"] == 1
    assert E.by_rule(db) == {}
    assert E.audit(db)["verdict"] == "INSUFFICIENT DATA"


def test_a_row_that_records_its_fill_venue_is_auditable(tmp_path):
    db = _db(tmp_path)
    _load(db, _series(200, 0.0001, 0.002), basis_ok=True)
    assert RC.counts(db)["rows_auditable"] == 200
    assert E.by_rule(db)["4"]


def test_new_rows_are_marked_good_basis_by_default(tmp_path):
    db = _db(tmp_path)
    rid = RC.record_verdict(db, pair="A/USD", ts=1.0, direction=1,
                           forward_return=None, horizon_bars=5,
                           fill_price=100.0, venues_live=4,
                           rules_met=["4"], rules_unevaluable=[],
                           ref_venue="binance")
    assert db.execute("SELECT price_basis_ok FROM verdicts WHERE id=?",
                      (rid,)).fetchone()[0] == 1


# ── 3. overlapping rows are not independent evidence ────────────────────────

def test_heavily_overlapping_rows_do_not_reach_significance(tmp_path):
    """rho=0.8 means consecutive rows share ~80% of their variance.

    The naive t on this sample is comfortably past 1.65. The effective-n t is
    not, and the rule must NOT be graded on the naive one — this is precisely
    how the engine reported rule 4 as a significant loser at t=-2.13 from 721
    rows that contained about 305 independent observations.
    """
    db = _db(tmp_path)
    _load(db, _series(400, 0.0006, 0.0015, rho=0.8))
    r = E.audit(db)["rules"]["4"]

    assert abs(r["t_naive"]) > 1.65, "fixture should trip the naive threshold"
    assert r["autocorr"] > 0.4
    assert r["n_eff"] < r["n"] * 0.7, "effective n must shrink for an AR(1) sample"
    assert abs(r["t"]) < abs(r["t_naive"])
    assert r["bucket"] in ("inconclusive", "insufficient"), (
        f"overlapping evidence graded {r['bucket']} on t_naive={r['t_naive']:.2f}")


def test_the_same_mean_on_independent_rows_does_grade(tmp_path):
    """The control. Without this, the test above would pass merely because the
    auditor is broken in the other direction."""
    db = _db(tmp_path)
    _load(db, _series(400, 0.0006, 0.0015, rho=0.0))
    r = E.audit(db)["rules"]["4"]
    assert r["autocorr"] < 0.15
    assert r["n_eff"] > r["n"] * 0.85
    # with no overlap to correct for, the two statistics must agree
    assert abs(r["t"] - r["t_naive"]) < 0.05 * max(1.0, abs(r["t_naive"]))


def test_effective_n_is_bounded_by_the_sample_size():
    assert E.effective_n(_series(50, 0.0, 0.01, rho=0.0))[0] <= 50
    assert E.effective_n(_series(50, 0.0, 0.01, rho=0.95))[0] < 15
    assert E.effective_n([0.1, 0.2])[0] >= 1.0


# ── 4. costs are not assumed away ───────────────────────────────────────────

def test_round_trip_cost_matches_this_repos_established_figure():
    """The sibling engine's audit used 0.11% for a Binance perp round trip.

    The fee+slip component here is that same 11.0bps. On top of it sits one
    full venue spread, because these returns are measured mid-to-mid and a
    real fill crosses half the spread on each side.
    """
    fee_slip = 2 * (E.FEE_BPS_PER_SIDE + E.SLIPPAGE_BPS_PER_SIDE)
    assert abs(fee_slip - 11.0) < 1e-9, "must stay comparable with STATUS.md"
    assert abs(E.round_trip_bps(1.0) - 12.0) < 1e-9
    assert abs(E.round_trip_bps(0.0) - 11.0) < 1e-9


def test_a_gross_positive_signal_that_cannot_pay_the_fee_is_a_drop(tmp_path):
    """The whole point of measuring net.

    Gross mean here is +3.0bps per signal, comfortably positive. The round trip
    is ~11bps. Trading it loses money, and a scanner that says "keep" here is
    telling the user to do the exact thing that costs them 8bps a time.
    """
    db = _db(tmp_path)
    _load(db, _series(600, 0.0003, 0.002, rho=0.0))
    r = E.audit(db)["rules"]["4"]
    assert r["mean_gross"] > 0
    assert r["mean"] < 0, "net mean must be negative"
    assert r["bucket"] == "drop"


def test_a_signal_that_beats_the_fee_is_reported_as_a_keep(tmp_path):
    db = _db(tmp_path)
    _load(db, _series(600, 0.0040, 0.006, rho=0.0))
    r = E.audit(db)["rules"]["4"]
    assert r["mean_gross"] > 0 and r["mean"] > 0
    assert r["bucket"] == "keep"


def test_cost_uses_the_rows_own_measured_spread(tmp_path):
    """The spread is measured per row, not assumed uniform across venues —
    they differ by up to 100x on this book."""
    assert E.round_trip_bps(0.024) < E.round_trip_bps(2.391)


# ── 5. multiple comparisons ─────────────────────────────────────────────────

def test_the_threshold_widens_as_more_cells_are_graded():
    """Grading 20 cells at a nominal 5% and calling anything past 1.65 a
    finding produces about one false positive per pass, by construction."""
    assert E._bonferroni_t(1) < 1.75
    assert E._bonferroni_t(20) > E._bonferroni_t(1)
    assert E._bonferroni_t(20) > 2.5
    assert E._bonferroni_t(40) > E._bonferroni_t(20)


def test_the_audit_reports_how_many_cells_it_graded(tmp_path):
    """A correction nobody can see is a correction that gets removed."""
    db = _db(tmp_path)
    _load(db, _series(300, 0.0001, 0.002, rho=0.0), pair="A/USD")
    _load(db, _series(300, 0.0001, 0.002, rho=0.0, seed=9), pair="B/USD")
    a = E.audit(db)
    assert a["n_tests"] >= 2
    assert a["min_t"] == E._bonferroni_t(a["n_tests"])
    assert a["min_t"] > abs(E.DEFAULT_MIN_T)


def test_a_marginal_result_at_the_uncorrected_threshold_is_not_a_finding(tmp_path):
    """A result landing BETWEEN the bare 1.65 constant and the Bonferroni bar
    must not be graded as a finding in either direction.

    The fixture is built to land in that band rather than approximately near
    it: the net mean is set to `t_target * sd/sqrt(n)` with t_target chosen
    between the two thresholds, and the gross mean adds back exactly one round
    trip. Without that the test would be asserting on whatever the seed
    happened to produce.
    """
    n, sd = 300, 0.0015
    bar = E._bonferroni_t(4)
    t_target = (abs(E.DEFAULT_MIN_T) + bar) / 2.0
    net_target = t_target * (sd / math.sqrt(n))
    gross = net_target + E.round_trip_bps(1.0) / 10_000.0

    db = _db(tmp_path)
    _load(db, _series(n, gross, sd, rho=0.0), pair="A/USD")
    _load(db, _series(n, gross, sd, rho=0.0, seed=11), pair="B/USD")
    a = E.audit(db)

    in_band = 0
    for key in ("rules", "pairs"):
        for k, r in a[key].items():
            if r["t"] is None:
                continue
            if abs(E.DEFAULT_MIN_T) < abs(r["t"]) < bar:
                in_band += 1
                assert r["bucket"] in ("inconclusive", "insufficient"), (
                    f"{key}/{k} graded {r['bucket']} at t={r['t']:.2f}, inside "
                    f"the band ({abs(E.DEFAULT_MIN_T):.2f}, {bar:.2f}) the "
                    f"correction exists to reject")
    assert in_band > 0, "fixture did not land in the band; test would be vacuous"


# ── 6. min_n applies to EFFECTIVE n, not raw rows ───────────────────────────

def test_min_n_is_applied_to_effective_n(tmp_path):
    db = _db(tmp_path)
    _load(db, _series(400, 0.0002, 0.0015, rho=0.95))
    r = E.audit(db)["rules"]["4"]
    assert r["n"] >= 50
    assert r["n_eff"] < 50
    assert r["bucket"] == "insufficient"
    assert "n_eff" in r["why"]


# ── 7. the three dead rules can now fire ────────────────────────────────────

def _feat(**kw):
    base = dict(n_venues=4, n_venues_with_tape=4, basis_bps={}, basis_z={},
                basis_dispersion_bps=None, dispersion_in_spreads=None,
                flow_by_venue={}, flow_divergence=None, flow_median=None,
                touch_imbalance={}, spread_bps={}, price_move_bps={},
                depth_total={}, thin_coverage=[], missing_venue_data=[])
    base.update(kw)
    return F.CrossVenueFeatures(**base)


def test_a_thin_but_wide_tape_is_still_rejected():
    """Kraken's measured shape on a thin pair: 4 trades spanning 25s.

    A span-only gate accepts this. It must be rejected, because a buy/sell
    ratio from four trades can only be 0, 0.25, 0.5, 0.75 or 1.
    """
    okx = Book(bid=100.0, bids=[(100.0, 1.0)], asks=[(100.1, 1.0)])
    snaps = {
        "binance": {"book": okx, "tape": {"delta_ratio": 0.9, "coverage_s": 60.0,
                                           "n_trades": 400}},
        "kraken": {"book": okx, "tape": {"delta_ratio": 0.1, "coverage_s": 25.0,
                                          "n_trades": 4}},
    }
    f = F.compute(snaps, min_coverage_s=5.0, min_trades=50)
    assert "binance" in f.flow_by_venue
    assert "kraken" not in f.flow_by_venue
    assert "kraken" in f.thin_coverage


def test_a_dense_but_short_tape_is_accepted():
    """OKX's measured shape: 500 trades over 5.8s. Plenty of observations."""
    okx = Book(bid=100.0, bids=[(100.0, 1.0)], asks=[(100.1, 1.0)])
    snaps = {"okx": {"book": okx, "tape": {"delta_ratio": 0.7, "coverage_s": 5.8,
                                            "n_trades": 500}}}
    f = F.compute(snaps, min_coverage_s=5.0, min_trades=50)
    assert f.flow_by_venue["okx"] == 0.7


def test_a_venue_below_the_declared_floor_is_excluded_from_flow():
    okx = Book(bid=100.0, bids=[(100.0, 1.0)], asks=[(100.1, 1.0)])
    snaps = {
        "binance": {"book": okx, "tape": {"delta_ratio": 0.9, "coverage_s": 60.0,
                                           "n_trades": 50}},
        "okx": {"book": okx, "tape": {"delta_ratio": 0.9, "coverage_s": 2.0,
                                        "n_trades": 3}},
    }
    f = F.compute(snaps, min_coverage_s=30.0)
    assert "binance" in f.flow_by_venue
    assert "okx" not in f.flow_by_venue
    assert "okx" in f.thin_coverage


# ── 10. the audit has to be runnable ────────────────────────────────────────

def test_expectancy_default_db_path_points_at_the_real_database():
    """`python expectancy.py` printed 'the recorder has not run yet' on an
    engine that had been recording for 42 hours, because the default path
    omitted data/."""
    import inspect
    src = inspect.getsource(E)
    assert '"data" / "scanner.db"' in src


def test_health_names_the_reference_venue_for_every_pair(tmp_path):
    """If the fill venue is not visible, a mismatch can only be found by
    reading the code."""
    sc = SC.Scanner(pairs=["ETH/USD", "SPCX/USD"], db_path=":memory:")
    h = sc.health()
    assert h["reference_venues"] == {"ETH/USD": "binance", "SPCX/USD": "binance"}
    assert h["tape_coverage_floor_s"] == 5.0
    assert h["tape_trade_floor"] == 50