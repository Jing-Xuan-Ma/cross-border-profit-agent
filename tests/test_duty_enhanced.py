from decimal import Decimal
from unittest import TestCase, main

from cross_border_profit_agent.duty import estimate_duty, list_hs_rules
from cross_border_profit_agent.models import Product


class DutyEnhancedTests(TestCase):
    def test_handles_missing_data(self):
        p = Product(title="Unknown Gadget")
        result = estimate_duty(p)
        self.assertIsNone(result.hs_code)
        self.assertEqual(result.duty_rate, Decimal("0"))
        self.assertLess(result.confidence, Decimal("0.5"))

    def test_identifies_cotton_textile(self):
        p = Product(title="Cotton Kitchen Towel", category="Kitchen", material="cotton")
        result = estimate_duty(p)
        self.assertEqual(result.hs_code, "6302.91.0005")

    def test_identifies_bamboo_cutting_board(self):
        p = Product(title="Bamboo Cutting Board", category="Kitchen", material="bamboo")
        result = estimate_duty(p)
        self.assertEqual(result.hs_code, "4419.11.0000")

    def test_identifies_yoga_mat(self):
        p = Product(title="TPE Yoga Mat", category="Sports", material="TPE")
        result = estimate_duty(p)
        self.assertEqual(result.hs_code, "9506.91.0000")

    def test_identifies_baby_bib(self):
        p = Product(title="Baby Silicone Bib", category="Baby", material="silicone")
        result = estimate_duty(p)
        self.assertEqual(result.hs_code, "3924.90.1000")

    def test_list_rules_returns_populated_list(self):
        rules = list_hs_rules()
        self.assertGreater(len(rules), 10)
        self.assertIn("hs_code", rules[0])
        self.assertIn("duty_rate", rules[0])


if __name__ == "__main__":
    main()