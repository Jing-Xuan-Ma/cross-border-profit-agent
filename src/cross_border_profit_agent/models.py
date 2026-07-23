"""Core domain models for Phase 1.

The first MVP intentionally uses only the Python standard library so the project
can run immediately on a clean machine. These models can be upgraded to Pydantic
without changing the business concepts.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from decimal import Decimal
from typing import Any


@dataclass(slots=True)
class Product:
    title: str
    category: str = "unknown"
    brand: str | None = None
    material: str | None = None
    weight_g: Decimal | None = None
    length_cm: Decimal | None = None
    width_cm: Decimal | None = None
    height_cm: Decimal | None = None
    pack_quantity: int = 1
    source_url: str | None = None


@dataclass(slots=True)
class SupplierOffer:
    source: str
    unit_price_cny: Decimal
    moq: int = 1
    domestic_shipping_cny: Decimal = Decimal("0")
    packaging_cny_per_unit: Decimal = Decimal("0")
    inspection_cny_per_unit: Decimal = Decimal("0")
    supplier_score: Decimal | None = None
    url: str | None = None


@dataclass(slots=True)
class MarketListing:
    platform: str
    selling_price_usd: Decimal
    asin: str | None = None
    referral_fee_rate: Decimal = Decimal("0.15")
    estimated_monthly_sales: int | None = None
    review_count: int | None = None
    rating: Decimal | None = None
    bsr: int | None = None
    url: str | None = None


@dataclass(slots=True)
class LogisticsEstimate:
    international_freight_usd_per_unit: Decimal
    insurance_usd_per_unit: Decimal = Decimal("0")
    customs_clearance_usd_per_unit: Decimal = Decimal("0")
    us_local_delivery_usd_per_unit: Decimal = Decimal("0")
    method: str = "manual"


@dataclass(slots=True)
class DutyEstimate:
    hs_code: str | None = None
    duty_rate: Decimal = Decimal("0")
    section_301_rate: Decimal = Decimal("0")
    confidence: Decimal = Decimal("0.5")
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ProductMatch:
    match_score: Decimal
    match_level: str
    reason: str
    uncertain_fields: list[str] = field(default_factory=list)


@dataclass(slots=True)
class AmazonFees:
    fba_fulfillment_fee_usd: Decimal = Decimal("0")
    storage_fee_usd_per_unit: Decimal = Decimal("0")
    inbound_placement_fee_usd: Decimal = Decimal("0")
    coupon_usd: Decimal = Decimal("0")


@dataclass(slots=True)
class BusinessAssumptions:
    exchange_rate_cny_per_usd: Decimal = Decimal("7.20")
    order_quantity: int = 100
    ad_cost_rate: Decimal = Decimal("0.12")
    return_loss_rate: Decimal = Decimal("0.05")
    fx_buffer_rate: Decimal = Decimal("0.02")
    min_net_margin: Decimal = Decimal("0.25")
    min_roi: Decimal = Decimal("0.50")


@dataclass(slots=True)
class CostBreakdown:
    product_cost_usd: Decimal
    domestic_shipping_usd: Decimal
    packaging_usd: Decimal
    inspection_usd: Decimal
    international_freight_usd: Decimal
    insurance_usd: Decimal
    duty_usd: Decimal
    customs_clearance_usd: Decimal
    us_local_delivery_usd: Decimal
    referral_fee_usd: Decimal
    fba_fulfillment_fee_usd: Decimal
    storage_fee_usd: Decimal
    inbound_placement_fee_usd: Decimal
    coupon_usd: Decimal
    ad_cost_usd: Decimal
    return_loss_usd: Decimal
    fx_buffer_usd: Decimal
    total_cost_usd: Decimal


@dataclass(slots=True)
class RiskAssessment:
    score: int
    level: str
    recommendation: str
    reasons: list[str]
    manual_checks: list[str]


@dataclass(slots=True)
class ProfitAnalysis:
    product: Product
    supplier_offer: SupplierOffer
    market_listing: MarketListing
    duty_estimate: DutyEstimate
    assumptions: BusinessAssumptions
    cost_breakdown: CostBreakdown
    net_profit_usd: Decimal
    net_margin: Decimal
    roi: Decimal
    risk: RiskAssessment


def to_plain_dict(value: Any) -> Any:
    """Serialize dataclasses and Decimals into JSON-friendly values."""
    if isinstance(value, Decimal):
        return float(value)
    if is_dataclass(value):
        return {key: to_plain_dict(item) for key, item in asdict(value).items()}
    if isinstance(value, list):
        return [to_plain_dict(item) for item in value]
    if isinstance(value, dict):
        return {key: to_plain_dict(item) for key, item in value.items()}
    return value
