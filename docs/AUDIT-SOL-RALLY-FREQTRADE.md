# Backtest audit — SOLRallyCatcher (Freqtrade)

**Date:** 2026-11-29 · **Source file:** `Qwen_python_20261129_zadhmsr08-sol rally-strategy-freqtrade.py`
**Data:** Binance USDⓈ-M SOLUSDT 1h, **54,419 bars, 2020-09-14 → 2026-11-29** (downloaded from `fapi.binance.com`), 6,880 funding-rate points.
**Config:** 10,000 USDT wallet, 1,000 USDT fixed stake, 1 open trade, `trading_mode=futures`, **fee 0.04 % per side** (`fee_open`/`fee_close` verified in the trade records), no leverage change, `startup_candle_count=200` added for the warmup fix.
**Tool:** freqtrade 2026.8-dev, `backtesting --fee 0.0004 --cache none --export trades`.

---

## 1. Bottom line

**Do not trade this strategy.** The original backtest loses **−42.57 %** (4,257 USDT on 10,000) with a **43.16 % max drawdown**, despite a 72.9 % win rate. No parameter variant I tested produced positive expectancy out of sample. The few variants that look profitable over the full history turn negative in 2025–2026.

This is research and education, not financial advice.

---

## 2. Headline result (original strategy, full history)

| Metric | Value |
|---|---:|
| Trades | 469 |
| Win rate | 72.9 % (342 wins / 127 losses) |
| Net PnL | **−4,257.38 USDT (−42.57 %)** |
| Avg trade | −0.91 % / **−9.08 USDT** |
| Profit factor | 0.77 |
| Sharpe / Sortino / Calmar | −0.41 / −1.50 / −0.83 |
| Max drawdown | **43.16 %** (4,359.94 USDT), 2,053 days underwater |
| Best / worst trade | +280.19 / −150.74 USDT |

**The mechanism is pure payoff asymmetry:**

| Exit reason | Count | Total PnL | Avg / trade |
|---|---:|---:|---:|
| `trailing_stop_loss` (winners) | 318 | +13,147.38 | **+41.34** |
| `exit_signal` | 28 | +981.30 | +35.05 |
| `stop_loss` (−15 %) | 122 | **−18,379.63** | **−150.65** |
| `force_exit` | 1 | −6.44 | −6.44 |

At +41 average win and −151 average loss, break-even needs a **78.6 %** win rate. The strategy delivers 72.9 %. The 26 % of trades that hit the hard stop erase everything the other 74 % earn.

Funding is not modelled by freqtrade (`funding_fees = 0` in every trade). An external estimate using the real funding rates and entry notional adds **−51.81 USDT**, taking the result to −4,309.19 (−43.09 %). It does not change the conclusion.

---

## 3. Auditor checklist

| Check | Verdict | Evidence / line |
|---|---|---|
| Look-ahead bias | **OK** | RSI/MACD/EMA/ATR/VWAP at lines 66–113 use the current (closed) bar only; freqtrade fills at the **next bar open**. No `security()`-style repaint. |
| Indicator warmup | **Problem → fixed** | No `startup_candle_count` in the original (class starts line 9), so the EMA200 was recomputed from each timerange start. Added `startup_candle_count = 200`. Full-period result unchanged (−42.57 %); split-window results now comparable. |
| Survivorship / selection bias | **Problem** | Docstring lines 11–13: "based on the analysis of the top 20 rallies of SOLUSDT (2020–2026)". One pair, chosen *because* it had the rallies. Nothing here generalises to BTC, ETH, etc. |
| Missing costs | **Partial** | Fees: OK (0.04 %/side, verified). Funding: **problem** — freqtrade reports `funding_fees = 0`; external estimate −51.81 USDT added. Slippage/liquidity: **can't tell** — none modelled. |
| Overfitting | **Problem** | Thresholds (RSI 40/35/80, EMA200 ×1.05/×1.20, VWAP 2 %, trailing 3 %/5 %, stop 15 %) were mined from the same history being tested. I tried 17 variants — a heavy multiple-testing penalty. |
| No out-of-sample test | **Problem → carved out** | Strategy author used 2020–2026, so no truly untouched window exists. I used **2025-01-01 → 2026-11-29** as a pseudo-OOS; it is still contaminated by the author's design process. All variants are negative there. |
| Too few trades | **Mixed** | Full period 469 is adequate. Pseudo-OOS: 96 (baseline, borderline), 25–44 for the best-looking variants — **too few** to claim edge. |
| Outlier-driven results | **Problem** | 122 identical −150.74 stop-outs dominate the loss. The "profitable" no-stop variant has a worst trade of −716.54 and a 91-day hold. |
| Unrealistic fills | **Can't tell** | Entries and signal exits fill at the next 1h bar open with no slippage or depth model; in a fast rally a market fill can be materially worse. |
| Dead code / hygiene | **Note** | `merge_informative_pair` imported (line 3) and `informative_pairs()` defined (lines 229–235) but never used — the 4h "informative timeframe" does nothing. `confirm_trade_entry` (197–205) always returns True. |

---

## 4. Before / after: stop-loss sweep (full history)

All runs keep the original entry, exits and trailing stop; only the hard stop changes.

| Stop | Trades | Win % | Net % | Max DD % |
|---:|---:|---:|---:|---:|
| **−15 % (original)** | 469 | 72.9 | −42.57 | 43.16 |
| −12 % | 545 | 66.8 | −62.03 | 62.52 |
| −10 % | 638 | 63.8 | −64.14 | 64.61 |
| −8 % | 725 | 58.1 | −69.19 | 69.62 |
| −6 % | 927 | 50.8 | −80.38 | 81.09 |

Tightening the stop makes it **much worse**: more stop-outs, more re-entries, bigger drawdown. This is the same failure mode seen in the neutral grid bot — the stop is not protecting capital, it is generating churn.

---

## 5. Before / after: trailing stop and entry filter

| Variant | Trades | Win % | Net % | Max DD % |
|---|---:|---:|---:|---:|
| Original | 469 | 72.9 | −42.57 | 43.16 |
| Trailing 6 % after 10 %, stop −8 % | 552 | 44.2 | −45.78 | 48.93 |
| Trailing 8 % after 12 %, stop −8 % | 499 | 40.3 | −20.31 | 31.16 |
| Trailing 10 % after 15 %, stop −8 % | 444 | 36.5 | **−9.56** | 26.11 |
| Trend filter only (`ema50 > ema200`) | 234 | 73.1 | **−14.33** | 19.76 |
| Trend filter + trailing 8 %/12 % + stop −8 % | 204 | 44.1 | **+10.06** | 9.52 |
| No hard stop, trailing 8 %/12 % | 117 | 69.2 | **+15.01** | 14.63 |
| No hard stop, trailing 6 %/10 % | 128 | 71.9 | +8.02 | 15.75 |
| No hard stop, trailing 10 %/15 % | 102 | 66.7 | +19.13 | 13.70 |

The trend filter roughly triples the result (−42.57 % → −14.33 %) by avoiding oversold entries inside a downtrend. Letting winners run helps further. But every one of the three "profitable" rows depends on the full history and collapses in the recent period.

---

## 6. Out-of-sample reality check (2025-01 → 2026-11)

| Variant | Trades | Win % | Net % | Max DD % |
|---|---:|---:|---:|---:|
| Original | 96 | 69.8 | −11.63 | 11.82 |
| Trailing 8 %/12 %, stop −8 % | 98 | 37.8 | −13.02 | 15.88 |
| Trailing 10 %/15 %, stop −8 % | 88 | 34.1 | −13.19 | 16.38 |
| No hard stop, trailing 8 %/12 % | 29 | 58.6 | −7.06 | 9.50 |
| No hard stop, trailing 6 %/10 % | 32 | 62.5 | −8.08 | 9.39 |
| No hard stop, trailing 10 %/15 % | 25 | 56.0 | −7.13 | 9.58 |
| Trend filter only | 57 | 70.2 | −5.58 | 6.32 |
| Trend filter + trailing 8 %/12 % | 44 | 45.5 | **−1.24** | 4.57 |

**Every single variant is negative out of sample.** The best one is only flat-to-slightly-negative and has just 44 trades.

Why the full-history "winners" are an illusion — yearly PnL:

| Year | Original | No hard stop |
|---|---:|---:|
| 2020 | −963.8 | −212.1 |
| 2021 | +46.9 | +2,124.9 |
| 2022 | −2,485.8 | −1,556.0 |
| 2023 | +477.6 | +999.0 |
| 2024 | −192.4 | +1,012.0 |
| 2025 | −488.8 | −297.9 |
| 2026 YTD | −651.1 | −568.4 |

The no-stop result is carried by 2021, 2023 and 2024. In 2025 and 2026 it loses money, and it does so with 25–32 trades — far too few to be evidence of anything.

---

## 7. Verdict

1. **The strategy has no demonstrated edge.** Out-of-sample expectancy is negative under every variant tested, once costs are included.
2. **The −15 % hard stop is the mechanical loss engine** (122 × −150.74 USDT), but simply changing it does not fix the strategy — tighter stops are worse, removing it only exchanges a frequent small bleed for rare large losses (worst −716.54, 91-day holds).
3. **The entry logic is the deeper problem**: "oversold + below EMA200 + negative MACD" buys falling knives. Adding `ema50 > ema200` is the only change that improved both the full period and the OOS window, but not enough to reach positive expectancy.
4. **Before any live use you would need**: a genuinely untouched hold-out window, walk-forward optimisation with purge/embargo, several pairs (not just the one whose rallies inspired the rules), explicit funding and slippage in the backtest, and a regime split. With 25–44 OOS trades, even the best variant is statistically indistinguishable from noise.

---

## 8. Files created

| File | Purpose |
|---|---|
| `user_data/strategies/SOLRallyCatcher.py` | Copy of the attached strategy (unmodified) |
| `user_data/strategies/SOLWarm.py`, `SOLStop6/8/10/12.py`, `SOLTrailMid/Wide/Far.py`, `SOLNoStop*.py`, `SOLTrend*.py` | Audit variants |
| `user_data/config_sol_rally.json` | Backtest config (10,000 wallet, 1,000 stake, 0.04 % fee) |
| `user_data/data/binance/futures/SOL_USDT_USDT-1h-futures.feather` | 54,419 1h bars used by freqtrade |
| `user_data/backtest_results/backtest-result-*.zip` | 18 backtest result snapshots |
| `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\` | Fetch script, analysis scripts, per-run logs |
