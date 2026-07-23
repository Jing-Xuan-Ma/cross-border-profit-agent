from decimal import Decimal
from unittest import TestCase, main

from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.models import (
    AmazonFees,
    BusinessAssumptions,
    DutyEstimate,
    LogisticsEstimate,
    MarketListing,
    Product,
    SupplierOffer,
)


class ProfitCalculatorTests(TestCase):
    def test_analyze_profit_calculates_margin_and_recommendation(self):
        analysis = analyze_profit(
            product=Product(title="Silicone Dish Drying Mat", category="Kitchen"),
            supplier_offer=SupplierOffer(
                source="1688",
                unit_price_cny=Decimal("8.50"),
                domestic_shipping_cny=Decimal("60"),
                packaging_cny_per_unit=Decimal("0.60"),
                inspection_cny_per_unit=Decimal("0.20"),
            ),
            market_listing=MarketListing(
                platform="Amazon",
                selling_price_usd=Decimal("12.99"),
                referral_fee_rate=Decimal("0.15"),
            ),
            logistics=LogisticsEstimate(
                international_freight_usd_per_unit=Decimal("1.20"),
                insurance_usd_per_unit=Decimal("0.05"),
                customs_clearance_usd_per_unit=Decimal("0.20"),
                us_local_delivery_usd_per_unit=Decimal("0.30"),
            ),
            duty_estimate=DutyEstimate(
                hs_code="3924.10.4000",
                duty_rate=Decimal("0.034"),
                section_301_rate=Decimal("0.25"),
                confidence=Decimal("0.65"),
            ),
            amazon_fees=AmazonFees(
                fba_fulfillment_fee_usd=Decimal("3.22"),
                storage_fee_usd_per_unit=Decimal("0.08"),
                inbound_placement_fee_usd=Decimal("0.21"),
            ),
            assumptions=BusinessAssumptions(
                exchange_rate_cny_per_usd=Decimal("7.20"),
                order_quantity=100,
            ),
        )

        self.assertEqual(analysis.cost_breakdown.product_cost_usd, Decimal("1.18"))
        self.assertGreater(analysis.cost_breakdown.total_cost_usd, Decimal("0"))
        self.assertLess(analysis.net_margin, Decimal("0.25"))
        self.assertEqual(analysis.risk.recommendation, "watch_carefully")
        self.assertIn("人工确认 HS Code 和最终关税", analysis.risk.manual_checks)

    def test_rejects_invalid_selling_price(self):
        with self.assertRaises(ValueError):
            analyze_profit(
                product=Product(title="Bad input"),
                supplier_offer=SupplierOffer(source="1688", unit_price_cny=Decimal("1")),
                market_listing=MarketListing(platform="Amazon", selling_price_usd=Decimal("0")),
                logistics=LogisticsEstimate(international_freight_usd_per_unit=Decimal("1")),
            )


if __name__ == "__main__":
    main()
