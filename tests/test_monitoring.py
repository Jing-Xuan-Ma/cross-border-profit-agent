from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.models import (
    BusinessAssumptions,
    LogisticsEstimate,
    MarketListing,
    Product,
    SupplierOffer,
)
from cross_border_profit_agent.monitoring import (
    build_watch_rule,
    delete_watch_rule,
    evaluate_watch_rule,
    generate_watch_report,
    load_watch_rules,
    upsert_watch_rule,
)


class MonitoringTests(TestCase):
    def test_evaluate_watch_rule_ok_when_thresholds_pass(self):
        analysis = _analysis(selling_price_usd=Decimal("20"))
        evaluation = evaluate_watch_rule(analysis)

        self.assertEqual(evaluation.status, "ok")
        self.assertEqual(evaluation.alerts, [])

    def test_evaluate_watch_rule_alerts_when_margin_and_roi_drop(self):
        analysis = _analysis(selling_price_usd=Decimal("6"))
        rule = build_watch_rule(min_net_margin=Decimal("0.25"), min_roi=Decimal("2.00"))

        evaluation = evaluate_watch_rule(analysis, rule)

        self.assertEqual(evaluation.status, "alert")
        self.assertIn("net_margin", {a.metric for a in evaluation.alerts})
        self.assertIn("roi", {a.metric for a in evaluation.alerts})

    def test_generate_watch_report_summarizes_alerts_and_opportunities(self):
        ok = evaluate_watch_rule(_analysis(selling_price_usd=Decimal("20")))
        alert = evaluate_watch_rule(_analysis(selling_price_usd=Decimal("6")))

        report = generate_watch_report([ok, alert])

        self.assertEqual(report["summary"]["total"], 2)
        self.assertEqual(report["summary"]["ok"], 1)
        self.assertEqual(report["summary"]["alerting"], 1)

    def test_watch_rules_can_be_saved_updated_and_removed(self):
        with TemporaryDirectory() as tmp:
            path = f"{tmp}/watch_rules.json"
            rule = build_watch_rule(
                product_id="sku-1",
                title="Silicone Mat",
                input_path="examples/sample_pipeline_input.json",
                csv_paths=["examples/sample_suppliers.csv"],
                min_net_margin=Decimal("0.30"),
            )

            upsert_watch_rule(path, rule)
            loaded = load_watch_rules(path)

            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].product_id, "sku-1")
            self.assertEqual(loaded[0].input_path, "examples/sample_pipeline_input.json")
            self.assertEqual(loaded[0].csv_paths, ["examples/sample_suppliers.csv"])
            self.assertEqual(loaded[0].min_net_margin, Decimal("0.30"))

            updated = build_watch_rule(
                product_id="sku-1",
                title="Silicone Mat",
                min_net_margin=Decimal("0.35"),
            )
            upsert_watch_rule(path, updated)

            loaded = load_watch_rules(path)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].min_net_margin, Decimal("0.35"))
            self.assertTrue(delete_watch_rule(path, "sku-1"))
            self.assertEqual(load_watch_rules(path), [])


def _analysis(selling_price_usd: Decimal):
    return analyze_profit(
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
            selling_price_usd=selling_price_usd,
            referral_fee_rate=Decimal("0.15"),
        ),
        logistics=LogisticsEstimate(
            international_freight_usd_per_unit=Decimal("1.20"),
            insurance_usd_per_unit=Decimal("0.05"),
            customs_clearance_usd_per_unit=Decimal("0.20"),
            us_local_delivery_usd_per_unit=Decimal("0.30"),
        ),
        assumptions=BusinessAssumptions(exchange_rate_cny_per_usd=Decimal("7.20")),
    )


if __name__ == "__main__":
    main()
