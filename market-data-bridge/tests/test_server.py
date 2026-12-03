import asyncio
import unittest

import server
from fastapi import HTTPException


class ServerContractTests(unittest.TestCase):
    def test_routes_expose_binance_data_not_legacy_integrations(self):
        paths = {route.path for route in server.app.routes}
        self.assertIn("/health", paths)
        self.assertIn("/dom/{symbol}", paths)
        self.assertIn("/cvd/{symbol}", paths)
        self.assertIn("/derivatives/{symbol}", paths)
        self.assertIn("/liquidations", paths)
        self.assertNotIn("/alerta-atas", paths)
        self.assertNotIn("/analizar", paths)
        self.assertNotIn("/state/{ticker}", paths)

    def test_health_identifies_service_and_source(self):
        health = asyncio.run(server.health())
        self.assertEqual(health["service"], "binance-market-data")
        self.assertEqual(health["source"], "binance_futures")

    def test_unknown_symbol_returns_not_found(self):
        with self.assertRaises(HTTPException) as caught:
            asyncio.run(server.dom_one("NOTREAL"))
        self.assertEqual(caught.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
