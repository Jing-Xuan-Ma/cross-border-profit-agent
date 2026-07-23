"""Simple rule-based risk and recommendation engine for the MVP."""

from __future__ import annotations

from decimal import Decimal

from cross_border_profit_agent.models import (
    BusinessAssumptions,
    DutyEstimate,
    MarketListing,
    Product,
    RiskAssessment,
    SupplierOffer,
)


HIGH_RISK_KEYWORDS = {
    "battery": "带电/电池产品需要确认运输限制和认证要求",
    "children": "儿童用品需要确认 CPSIA 等合规要求",
    "baby": "婴幼儿用品需要确认安全和标签要求",
    "food": "食品或食品接触产品需要确认 FDA/材料合规",
    "cosmetic": "化妆品需要确认 FDA/MoCRA 要求",
    "medical": "医疗相关产品合规风险较高",
    "magnet": "磁性产品可能存在物流限制",
}


def assess_risk(
    product: Product,
    supplier_offer: SupplierOffer,
    market_listing: MarketListing,
    duty_estimate: DutyEstimate,
    assumptions: BusinessAssumptions,
    net_margin: Decimal,
    roi: Decimal,
) -> RiskAssessment:
    score = 100
    reasons: list[str] = []
    manual_checks: list[str] = []

    if net_margin < assumptions.min_net_margin:
        score -= 25
        reasons.append("净利润率低于目标阈值")
    else:
        reasons.append("净利润率达到目标阈值")

    if roi < assumptions.min_roi:
        score -= 20
        reasons.append("ROI 低于目标阈值")
    else:
        reasons.append("ROI 达到目标阈值")

    total_duty_rate = duty_estimate.duty_rate + duty_estimate.section_301_rate
    if total_duty_rate >= Decimal("0.20"):
        score -= 15
        reasons.append("关税或额外关税较高")
    if duty_estimate.confidence < Decimal("0.70"):
        score -= 10
        manual_checks.append("人工确认 HS Code 和最终关税")

    title_blob = " ".join(
        item.lower()
        for item in [product.title, product.category, product.material or ""]
    )
    for keyword, warning in HIGH_RISK_KEYWORDS.items():
        if keyword in title_blob:
            score -= 8
            manual_checks.append(warning)

    if market_listing.review_count is not None and market_listing.review_count > 3000:
        score -= 8
        reasons.append("Review 门槛较高，新品竞争压力较大")

    if supplier_offer.moq > assumptions.order_quantity:
        score -= 8
        reasons.append("供应商 MOQ 高于计划测试采购量")

    score = max(0, min(100, score))
    if score >= 85:
        level = "low"
        recommendation = "priority_follow_up"
    elif score >= 70:
        level = "medium"
        recommendation = "small_batch_test"
    elif score >= 50:
        level = "high"
        recommendation = "watch_carefully"
    else:
        level = "very_high"
        recommendation = "not_recommended"

    if not manual_checks:
        manual_checks.append("抽样确认质量、包装、标签和最终平台费用")

    return RiskAssessment(
        score=score,
        level=level,
        recommendation=recommendation,
        reasons=reasons,
        manual_checks=manual_checks,
    )
