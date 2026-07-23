"""Report rendering helpers."""

from __future__ import annotations

from cross_border_profit_agent.models import ProfitAnalysis


def render_markdown(analysis: ProfitAnalysis) -> str:
    costs = analysis.cost_breakdown
    risk = analysis.risk
    checks = "\n".join(f"- {item}" for item in risk.manual_checks)
    reasons = "\n".join(f"- {item}" for item in risk.reasons)

    return f"""# Product Profit Analysis

## Summary

- Product: {analysis.product.title}
- Platform: {analysis.market_listing.platform}
- Selling price: ${analysis.market_listing.selling_price_usd}
- Total cost: ${costs.total_cost_usd}
- Net profit: ${analysis.net_profit_usd}
- Net margin: {analysis.net_margin:.2%}
- ROI: {analysis.roi:.2%}
- Risk score: {risk.score}/100
- Risk level: {risk.level}
- Recommendation: {risk.recommendation}

## Cost Breakdown

- Product cost: ${costs.product_cost_usd}
- Domestic shipping: ${costs.domestic_shipping_usd}
- Packaging: ${costs.packaging_usd}
- Inspection: ${costs.inspection_usd}
- International freight: ${costs.international_freight_usd}
- Insurance: ${costs.insurance_usd}
- Duty: ${costs.duty_usd}
- Customs clearance: ${costs.customs_clearance_usd}
- US local delivery: ${costs.us_local_delivery_usd}
- Amazon referral fee: ${costs.referral_fee_usd}
- FBA fulfillment fee: ${costs.fba_fulfillment_fee_usd}
- Storage fee: ${costs.storage_fee_usd}
- Inbound placement fee: ${costs.inbound_placement_fee_usd}
- Coupon: ${costs.coupon_usd}
- Ad cost: ${costs.ad_cost_usd}
- Return loss: ${costs.return_loss_usd}
- FX buffer: ${costs.fx_buffer_usd}

## Risk Reasons

{reasons}

## Manual Checks

{checks}
""".strip()
