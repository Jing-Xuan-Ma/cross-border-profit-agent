from decimal import Decimal
from unittest import TestCase, main

from cross_border_profit_agent.rates import get_rate_cny_per_usd


class RateTests(TestCase):
    def test_rate_returns_expected_type(self):
        result = get_rate_cny_per_usd()
        self.assertIsInstance(result.rate, Decimal)
        self.assertGreater(result.rate, Decimal("0"))
        self.assertIn(result.source, {"cache", "fallback", "exchangerate-api"})
        self.assertTrue(result.cached or not result.cached)

    def test_rate_decimal(self):
        from cross_border_profit_agent.rates import get_rate_cny_per_usd_decimal
        rate = get_rate_cny_per_usd_decimal()
        self.assertIsInstance(rate, Decimal)
        self.assertGreater(rate, Decimal("0"))


if __name__ == "__main__":
    main()