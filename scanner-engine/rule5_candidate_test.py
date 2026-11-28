"""REJECTED hypothesis — kept only as an audit record, NOT an active rule.

Result (2026-11-26): HELD_OUT t=-29.29, mean=-0.001198, win=25% -> refuted.
Operating mode is now read-only: no hypothesis and no rule may produce a side.

Pre-registered test of a candidate scanner rule R5.

Hypothesis (fixed before looking at outcomes):
  A short-horizon price continuation exists after a spread-normalized move:
  if the pair's fill price moved > +0.05% over the prior 5 ledger rows, go
  long; if < -0.05%, go short. Follow, not fade.

Controls fixed before the test:
  - signals at most every 5 rows per pair (horizon overlap / embargo)
  - costs: 5 + 0.5 bps per side (x2) + the row's own recorded spread
  - price basis must be OK (same SQL filter as expectancy.py)
  - walk-forward: train first 60% by ts, validate next 20%, HELD-OUT last 20%
  - Bonferroni threshold for the 3 cells graded
  - n_eff adjusted for lag-1 autocorrelation of the net return series
"""
import math
import sqlite3
from statistics import NormalDist

DB = r"C:\Users\Lenovo\trading-engines\scanner-engine\data\scanner.db"
THRESH = 0.0005          # 0.05%, fixed a priori
LOOKBACK = 5             # rows, fixed a priori
EMBARGO = 5              # rows between signals, fixed a priori
COST_FIXED = 0.0011      # 11 bps round trip

db = sqlite3.connect(DB)
rows = db.execute("""
  SELECT id, pair, ts, fill_price, forward_return, fill_spread_bps, price_basis_ok, direction
    FROM verdicts
   WHERE resolved=1 AND forward_return IS NOT NULL AND fill_price IS NOT NULL
   ORDER BY pair, ts
""").fetchall()

by_pair = {}
for r in rows:
    by_pair.setdefault(r[1], []).append(r)

signals = []
for pair, rs in by_pair.items():
    last = None
    for i, r in enumerate(rs):
        if r[6] != 1:            # price_basis_ok
            continue
        if i < LOOKBACK:
            continue
        if last is not None and i - last < EMBARGO:
            continue
        p_now, p_prev = float(r[3]), float(rs[i - LOOKBACK][3])
        if not p_now or not p_prev:
            continue
        mom = (p_now - p_prev) / p_prev
        if abs(mom) < THRESH:
            continue
        side = 1 if mom > 0 else -1
        spread = float(r[5]) if r[5] is not None else 1.0
        cost = COST_FIXED + spread / 10000.0
        net = side * float(r[4]) - cost
        signals.append({"pair": pair, "ts": float(r[2]), "net": net,
                        "gross": side * float(r[4]), "side": side})

signals.sort(key=lambda x: x["ts"])
n = len(signals)
print("signals:", n, "pairs:", sorted(set(s["pair"] for s in signals)))
if n < 30:
    raise SystemExit("insufficient data")

i1, i2 = int(n * 0.6), int(n * 0.8)
splits = {"train": signals[:i1], "validate": signals[i1:i2], "HELD_OUT": signals[i2:]}
zcrit = NormalDist().inv_cdf(1 - 0.05 / 3)   # 3 cells graded
print("Bonferroni t (3 cells):", round(zcrit, 3))

for name, ss in splits.items():
    rets = [s["net"] for s in ss]
    m = sum(rets) / len(rets)
    var = sum((x - m) ** 2 for x in rets) / max(1, len(rets) - 1)
    sd = math.sqrt(var)
    # n_eff, lag-1 autocorrelation
    mu = m
    num = sum((rets[i] - mu) * (rets[i - 1] - mu) for i in range(1, len(rets)))
    den = sum((x - mu) ** 2 for x in rets)
    rho = num / den if den else 0.0
    neff = len(rets) * (1 - rho) / (1 + rho) if -1 < rho < 1 else len(rets)
    t = m / (sd / math.sqrt(neff)) if sd else 0.0
    pos = sum(1 for x in rets if x > 0) / len(rets)
    ordered = sorted(rets, reverse=True)
    top5 = sum(ordered[:5]) / sum(rets) if sum(rets) > 0 else None
    print("%-9s n=%5d neff=%7.1f rho=%+.3f mean=%+.6f t=%+.2f win=%.1f%% top5=%s" %
          (name, len(rets), neff, rho, m, t, pos * 100,
           ("%.0f%%" % (top5 * 100)) if top5 is not None else "n/a"))
