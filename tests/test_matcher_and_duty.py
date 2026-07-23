from decimal import Decimal
from unittest import TestCase, main

from cross_border_profit_agent.duty import estimate_duty
from cross_border_profit_agent.matcher import match_products
from cross_border_profit_agent.models import Product


class MatcherAndDutyTests(TestCase):
    def test_match_products_scores_similar_items(self):
        market = Product(
            title="Silicone Dish Drying Mat",
            category="Kitchen",
            material="silicone",
            length_cm=Decimal("40"),
            width_cm=Decimal("30"),
            height_cm=Decimal("0.8"),
            weight_g=Decimal("300"),
        )
        supplier = Product(
            title="Silicone Dish Drying Mat Kitchen Counter Mat",
            category="Kitchen",
            material="silicone",
            length_cm=Decimal("40"),
            width_cm=Decimal("30"),
            height_cm=Decimal("0.8"),
            weight_g=Decimal("310"),
        )

        result = match_products(market, supplier)

        self.assertGreaterEqual(result.match_score, Decimal("0.65"))
        self.assertIn(result.match_level, {"medium", "high"})

    def test_estimate_duty_flags_silicone_kitchenware(self):
        estimate = estimate_duty(
            Product(
                title="Silicone Dish Drying Mat",
                category="Kitchen",
                material="silicone food contact",
            )
        )

        self.assertEqual(estimate.hs_code, "3924.10.4000")
        self.assertEqual(estimate.section_301_rate, Decimal("0.25"))
        self.assertLess(estimate.confidence, Decimal("0.70"))


if __name__ == "__main__":
    main()
