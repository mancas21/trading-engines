import time
import unittest

from core import MarketState


class MarketStateTests(unittest.TestCase):
    def setUp(self):
        self.state = MarketState(["BTCUSDT"])

    def test_trade_aggressor_sign_uses_buyer_maker_flag(self):
        self.state.on_trade("BTCUSDT", price=100.0, qty=2.0, buyer_is_maker=False, ts_ms=60_000)
        self.state.on_trade("BTCUSDT", price=101.0, qty=1.0, buyer_is_maker=True, ts_ms=61_000)
        snap = self.state.cvd("BTCUSDT")
        self.assertEqual(snap["buy_qty"], 2.0)
        self.assertEqual(snap["sell_qty"], 1.0)
        self.assertEqual(snap["delta_qty"], 1.0)

    def test_order_book_snapshot_reports_imbalance_and_source(self):
        self.state.set_depth("BTCUSDT", [[99, 3], [98, 1]], [[101, 1], [102, 1]], 90_000)
        snap = self.state.dom("BTCUSDT")
        self.assertEqual(snap["source"], "binance_futures")
        self.assertEqual(snap["best_bid"], 99.0)
        self.assertEqual(snap["best_ask"], 101.0)
        self.assertAlmostEqual(snap["imbalance_pct"], 33.3333333333)

    def test_liquidations_are_available_in_reverse_chronological_order(self):
        self.state.add_liquidation("BTCUSDT", {"timestamp": 2.0, "price": "101"})
        self.state.add_liquidation("BTCUSDT", {"timestamp": 1.0, "price": "100"})
        self.assertEqual([x["timestamp"] for x in self.state.liquidations()], [2.0, 1.0])

    def test_unknown_symbol_is_rejected(self):
        with self.assertRaises(ValueError):
            self.state.dom("NOTREAL")

    def test_imbalance_ema_is_seeded_then_smoothed(self):
        s = MarketState(["BTCUSDT"], imbalance_tau_s=10.0)
        s.set_depth("BTCUSDT", [[99, 3], [98, 1]], [[101, 1], [102, 1]], 1_000)    # +33.33%
        s.set_depth("BTCUSDT", [[99, 1], [98, 1]], [[101, 3], [102, 1]], 11_000)   # -33.33%, dt = tau
        snap = s.dom("BTCUSDT")
        self.assertAlmostEqual(snap["imbalance_pct"], -33.3333333333)
        # dt = tau -> alpha = 1-e^-1 ≈ 0.632: ema = 0.632*(-33.33) + 0.368*(+33.33) = -8.808
        self.assertAlmostEqual(snap["imbalance_ema_pct"], -8.808, places=2)

    def test_imbalance_ema_first_update_equals_instant(self):
        self.state.set_depth("BTCUSDT", [[99, 3], [98, 1]], [[101, 1], [102, 1]], 90_000)
        snap = self.state.dom("BTCUSDT")
        self.assertAlmostEqual(snap["imbalance_ema_pct"], snap["imbalance_pct"])

    def test_tape_window_aggregates_only_recent_trades(self):
        s = MarketState(["BTCUSDT"], tape_window_s=60.0)
        now = time.time()
        s.on_trade("BTCUSDT", 100.0, 2.0, False, int((now - 30) * 1000))   # buy, in window
        s.on_trade("BTCUSDT", 100.0, 1.0, True, int((now - 120) * 1000))   # sell, outside
        snap = s.cvd("BTCUSDT")
        self.assertEqual(snap["trades_window"], 1)
        self.assertAlmostEqual(snap["delta_usd_window"], 200.0)
        self.assertAlmostEqual(snap["buy_pct_window"], 100.0)
        # lifetime aggregates still include everything
        self.assertAlmostEqual(snap["delta_qty"], 1.0)

    def test_tape_window_empty_reports_none_not_zero(self):
        s = MarketState(["BTCUSDT"], tape_window_s=1.0)
        snap = s.cvd("BTCUSDT")
        self.assertIsNone(snap["delta_usd_window"])
        self.assertIsNone(snap["buy_pct_window"])


if __name__ == "__main__":
    unittest.main()


class TapeWindowCoverageTests(unittest.TestCase):
    def test_full_tape_reports_truncated_window(self):
        s = MarketState(["BTCUSDT"], tape_size=3, tape_window_s=3600.0)
        now_ms = int(time.time() * 1000)
        for i in range(5):  # 5 trades in a deque of 3: the oldest ones are gone
            s.on_trade("BTCUSDT", price=100.0 + i, qty=1.0, buyer_is_maker=False,
                       ts_ms=now_ms - (5 - i) * 1000)
        snap = s.cvd("BTCUSDT")
        self.assertEqual(snap["window_s"], 3600.0)
        self.assertTrue(snap["window_truncated"])
        self.assertLess(snap["window_covered_s"], 3600.0)
        self.assertGreater(snap["window_covered_s"], 0.0)

    def test_short_tape_reports_full_coverage_not_truncated(self):
        s = MarketState(["BTCUSDT"], tape_size=100, tape_window_s=3600.0)
        now_ms = int(time.time() * 1000)
        s.on_trade("BTCUSDT", price=100.0, qty=1.0, buyer_is_maker=False, ts_ms=now_ms - 60_000)
        snap = s.cvd("BTCUSDT")
        self.assertFalse(snap["window_truncated"])
        self.assertAlmostEqual(snap["window_covered_s"], 60.0, delta=2.0)

    def test_empty_tape_has_zero_coverage(self):
        snap = MarketState(["BTCUSDT"]).cvd("BTCUSDT")
        self.assertEqual(snap["window_covered_s"], 0.0)
        self.assertFalse(snap["window_truncated"])
