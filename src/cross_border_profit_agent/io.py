"""Input parsing helpers for the local CLI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cross_border_profit_agent.models import (
    AmazonFees,
    BusinessAssumptions,
    DutyEstimate,
    LogisticsEstimate,
    MarketListing,
    Product,
    SupplierOffer,
)
from cross_border_profit_agent.money import decimal


def load_json(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("input JSON must be an object")
    return data


def build_analysis_inputs(data: dict[str, Any]) -> dict[str, Any]:
    product_data = data["product"]
    supplier_data = data["supplier_offer"]
    market_data = data["market_listing"]
    logistics_data = data["logistics"]

    product = Product(
        title=product_data["title"],
        category=product_data.get("category", "unknown"),
        brand=product_data.get("brand"),
        material=product_data.get("material"),
        weight_g=_optional_decimal(product_data.get("weight_g")),
        length_cm=_optional_decimal(product_data.get("length_cm")),
        width_cm=_optional_decimal(product_data.get("width_cm")),
        height_cm=_optional_decimal(product_data.get("height_cm")),
        pack_quantity=int(product_data.get("pack_quantity", 1)),
        source_url=product_data.get("source_url"),
    )

    supplier_offer = SupplierOffer(
        source=supplier_data["source"],
        unit_price_cny=decimal(supplier_data["unit_price_cny"]),
        moq=int(supplier_data.get("moq", 1)),
        domestic_shipping_cny=decimal(supplier_data.get("domestic_shipping_cny", 0)),
        packaging_cny_per_unit=decimal(supplier_data.get("packaging_cny_per_unit", 0)),
        inspection_cny_per_unit=decimal(supplier_data.get("inspection_cny_per_unit", 0)),
        supplier_score=_optional_decimal(supplier_data.get("supplier_score")),
        url=supplier_data.get("url"),
    )

    market_listing = MarketListing(
        platform=market_data["platform"],
        selling_price_usd=decimal(market_data["selling_price_usd"]),
        asin=market_data.get("asin"),
        referral_fee_rate=decimal(market_data.get("referral_fee_rate", 0.15)),
        estimated_monthly_sales=market_data.get("estimated_monthly_sales"),
        review_count=market_data.get("review_count"),
        rating=_optional_decimal(market_data.get("rating")),
        bsr=market_data.get("bsr"),
        url=market_data.get("url"),
    )

    logistics = LogisticsEstimate(
        international_freight_usd_per_unit=decimal(
            logistics_data["international_freight_usd_per_unit"]
        ),
        insurance_usd_per_unit=decimal(logistics_data.get("insurance_usd_per_unit", 0)),
        customs_clearance_usd_per_unit=decimal(
            logistics_data.get("customs_clearance_usd_per_unit", 0)
        ),
        us_local_delivery_usd_per_unit=decimal(
            logistics_data.get("us_local_delivery_usd_per_unit", 0)
        ),
        method=logistics_data.get("method", "manual"),
    )

    duty_data = data.get("duty_estimate", {})
    duty_estimate = DutyEstimate(
        hs_code=duty_data.get("hs_code"),
        duty_rate=decimal(duty_data.get("duty_rate", 0)),
        section_301_rate=decimal(duty_data.get("section_301_rate", 0)),
        confidence=decimal(duty_data.get("confidence", 0.5)),
        notes=list(duty_data.get("notes", [])),
    )

    amazon_data = data.get("amazon_fees", {})
    amazon_fees = AmazonFees(
        fba_fulfillment_fee_usd=decimal(amazon_data.get("fba_fulfillment_fee_usd", 0)),
        storage_fee_usd_per_unit=decimal(amazon_data.get("storage_fee_usd_per_unit", 0)),
        inbound_placement_fee_usd=decimal(amazon_data.get("inbound_placement_fee_usd", 0)),
        coupon_usd=decimal(amazon_data.get("coupon_usd", 0)),
    )

    assumptions_data = data.get("assumptions", {})
    assumptions = BusinessAssumptions(
        exchange_rate_cny_per_usd=decimal(
            assumptions_data.get("exchange_rate_cny_per_usd", 7.2)
        ),
        order_quantity=int(assumptions_data.get("order_quantity", 100)),
        ad_cost_rate=decimal(assumptions_data.get("ad_cost_rate", 0.12)),
        return_loss_rate=decimal(assumptions_data.get("return_loss_rate", 0.05)),
        fx_buffer_rate=decimal(assumptions_data.get("fx_buffer_rate", 0.02)),
        min_net_margin=decimal(assumptions_data.get("min_net_margin", 0.25)),
        min_roi=decimal(assumptions_data.get("min_roi", 0.5)),
    )

    return {
        "product": product,
        "supplier_offer": supplier_offer,
        "market_listing": market_listing,
        "logistics": logistics,
        "duty_estimate": duty_estimate,
        "amazon_fees": amazon_fees,
        "assumptions": assumptions,
    }


def _optional_decimal(value: Any):
    return None if value is None else decimal(value)
