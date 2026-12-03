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


if __name__ == "__main__":
    unittest.main()
