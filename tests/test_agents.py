from decimal import Decimal
from pathlib import Path
from unittest import TestCase, main

from cross_border_profit_agent.agents import (
    CostCalculatorAgent,
    DecisionAgent,
    DutyComplianceAgent,
    MarketPriceAgent,
    PipelineContext,
    PipelineOrchestrator,
    ProductMatcherAgent,
    ProductParserAgent,
    SupplierSearchAgent,
    run_pipeline,
)
from cross_border_profit_agent.models import (
    AmazonFees,
    BusinessAssumptions,
    DutyEstimate,
    LogisticsEstimate,
    MarketListing,
    Product,
    SupplierOffer,
)


SAMPLE_INPUT = {
    "title": "Silicone Dish Drying Mat",
    "category": "Kitchen",
    "material": "silicone food contact",
    "weight_g": 300,
    "length_cm": 40,
    "width_cm": 30,
    "height_cm": 0.8,
    "supplier_offer": {
        "source": "1688",
        "unit_price_cny": 8.50,
        "moq": 100,
        "domestic_shipping_cny": 60,
        "packaging_cny_per_unit": 0.6,
        "inspection_cny_per_unit": 0.2,
    },
    "market_listing": {
        "platform": "Amazon",
        "selling_price_usd": 12.99,
        "referral_fee_rate": 0.15,
    },
}


class AgentTests(TestCase):
    def test_product_parser_creates_product(self):
        agent = ProductParserAgent()
        ctx = PipelineContext(raw_input=SAMPLE_INPUT)
        result = agent.run(ctx)
        self.assertTrue(result.success)
        self.assertIsNotNone(result.context_updates["product"])
        self.assertEqual(result.context_updates["product"].title, "Silicone Dish Drying Mat")

    def test_product_parser_missing_title(self):
        agent = ProductParserAgent()
        ctx = PipelineContext(raw_input={})
        result = agent.run(ctx)
        self.assertFalse(result.success)
        self.assertIn("Missing product title", result.errors)

    def test_supplier_search_from_manual(self):
        agent = SupplierSearchAgent()
        ctx = PipelineContext(raw_input=SAMPLE_INPUT)
        result = agent.run(ctx)
        self.assertTrue(result.success)
        self.assertEqual(len(result.context_updates["supplier_offers"]), 1)
        self.assertEqual(
            result.context_updates["selected_supplier"].unit_price_cny, Decimal("8.50")
        )

    def test_supplier_search_no_data(self):
        agent = SupplierSearchAgent()
        ctx = PipelineContext(raw_input={"title": "Test"})
        result = agent.run(ctx)
        self.assertFalse(result.success)

    def test_market_price_agent(self):
        agent = MarketPriceAgent()
        ctx = PipelineContext(raw_input=SAMPLE_INPUT)
        result = agent.run(ctx)
        self.assertTrue(result.success)
        self.assertEqual(
            result.context_updates["market_listing"].selling_price_usd, Decimal("12.99")
        )

    def test_duty_compliance_agent(self):
        agent = DutyComplianceAgent()
        ctx = PipelineContext(
            raw_input=SAMPLE_INPUT,
            product=Product(title="Silicone Mat", category="Kitchen", material="silicone"),
        )
        result = agent.run(ctx)
        self.assertTrue(result.success)
        self.assertEqual(result.context_updates["duty_estimate"].hs_code, "3924.10.4000")

    def test_decision_agent(self):
        agent = DecisionAgent()
        analysis = _fake_analysis()
        ctx = PipelineContext(
            raw_input=SAMPLE_INPUT,
            profit_analysis=analysis,
            product_match=None,
        )
        result = agent.run(ctx)
        self.assertTrue(result.success)
        decision = result.context_updates["decision"]
        self.assertIn("product_title", decision)
        self.assertIn("recommendation", decision)

    def test_full_pipeline_succeeds(self):
        result = run_pipeline(SAMPLE_INPUT)
        self.assertTrue(result["success"])
        self.assertIsNotNone(result["decision"])
        self.assertIsNotNone(result["analysis"])
        self.assertIn("logs", result)
        self.assertGreater(len(result["logs"]), 0)

    def test_orchestrator_lists_agents(self):
        orch = PipelineOrchestrator()
        agents = orch.list_agents()
        self.assertEqual(len(agents), 7)
        names = [a["name"] for a in agents]
        self.assertIn("product_parser", names)
        self.assertIn("decision", names)


def _fake_analysis():
    from cross_border_profit_agent.calculator import analyze_profit
    return analyze_profit(
        product=Product(title="Test"),
        supplier_offer=SupplierOffer(source="manual", unit_price_cny=Decimal("10")),
        market_listing=MarketListing(platform="Amazon", selling_price_usd=Decimal("20")),
        logistics=LogisticsEstimate(international_freight_usd_per_unit=Decimal("2")),
        duty_estimate=DutyEstimate(),
        amazon_fees=AmazonFees(),
        assumptions=BusinessAssumptions(),
    )


if __name__ == "__main__":
    main()