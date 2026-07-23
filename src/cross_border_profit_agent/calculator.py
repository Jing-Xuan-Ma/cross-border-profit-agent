"""Landed cost and profit calculator."""

from __future__ import annotations

from decimal import Decimal

from cross_border_profit_agent.models import (
    AmazonFees,
    BusinessAssumptions,
    CostBreakdown,
    DutyEstimate,
    LogisticsEstimate,
    MarketListing,
    Product,
    ProfitAnalysis,
    SupplierOffer,
)
from cross_border_profit_agent.money import cny_to_usd, money
from cross_border_profit_agent.risk import assess_risk


def analyze_profit(
    product: Product,
    supplier_offer: SupplierOffer,
    market_listing: MarketListing,
    logistics: LogisticsEstimate,
    duty_estimate: DutyEstimate | None = None,
    amazon_fees: AmazonFees | None = None,
    assumptions: BusinessAssumptions | None = None,
) -> ProfitAnalysis:
    duty_estimate = duty_estimate or DutyEstimate()
    amazon_fees = amazon_fees or AmazonFees()
    assumptions = assumptions or BusinessAssumptions()

    if assumptions.order_quantity <= 0:
        raise ValueError("order_quantity must be greater than 0")
    if supplier_offer.unit_price_cny < 0:
        raise ValueError("unit_price_cny cannot be negative")
    if market_listing.selling_price_usd <= 0:
        raise ValueError("selling_price_usd must be greater than 0")

    quantity = Decimal(assumptions.order_quantity)
    selling_price = money(market_listing.selling_price_usd)
    exchange_rate = assumptions.exchange_rate_cny_per_usd

    product_cost_usd = cny_to_usd(supplier_offer.unit_price_cny, exchange_rate)
    domestic_shipping_usd = cny_to_usd(supplier_offer.domestic_shipping_cny / quantity, exchange_rate)
    packaging_usd = cny_to_usd(supplier_offer.packaging_cny_per_unit, exchange_rate)
    inspection_usd = cny_to_usd(supplier_offer.inspection_cny_per_unit, exchange_rate)

    customs_value_usd = product_cost_usd + packaging_usd
    duty_rate = duty_estimate.duty_rate + duty_estimate.section_301_rate
    duty_usd = money(customs_value_usd * duty_rate)

    referral_fee_usd = money(selling_price * market_listing.referral_fee_rate)
    ad_cost_usd = money(selling_price * assumptions.ad_cost_rate)
    return_loss_usd = money(selling_price * assumptions.return_loss_rate)

    pre_fx_buffer_total = sum(
        [
            product_cost_usd,
            domestic_shipping_usd,
            packaging_usd,
            inspection_usd,
            money(logistics.international_freight_usd_per_unit),
            money(logistics.insurance_usd_per_unit),
            duty_usd,
            money(logistics.customs_clearance_usd_per_unit),
            money(logistics.us_local_delivery_usd_per_unit),
            referral_fee_usd,
            money(amazon_fees.fba_fulfillment_fee_usd),
            money(amazon_fees.storage_fee_usd_per_unit),
            money(amazon_fees.inbound_placement_fee_usd),
            money(amazon_fees.coupon_usd),
            ad_cost_usd,
            return_loss_usd,
        ],
        Decimal("0"),
    )
    fx_buffer_usd = money(pre_fx_buffer_total * assumptions.fx_buffer_rate)
    total_cost_usd = money(pre_fx_buffer_total + fx_buffer_usd)
    net_profit_usd = money(selling_price - total_cost_usd)
    net_margin = (net_profit_usd / selling_price).quantize(Decimal("0.0001"))

    purchase_base = product_cost_usd + domestic_shipping_usd + packaging_usd + inspection_usd
    roi = (net_profit_usd / purchase_base).quantize(Decimal("0.0001")) if purchase_base else Decimal("0")

    cost_breakdown = CostBreakdown(
        product_cost_usd=product_cost_usd,
        domestic_shipping_usd=domestic_shipping_usd,
        packaging_usd=packaging_usd,
        inspection_usd=inspection_usd,
        international_freight_usd=money(logistics.international_freight_usd_per_unit),
        insurance_usd=money(logistics.insurance_usd_per_unit),
        duty_usd=duty_usd,
        customs_clearance_usd=money(logistics.customs_clearance_usd_per_unit),
        us_local_delivery_usd=money(logistics.us_local_delivery_usd_per_unit),
        referral_fee_usd=referral_fee_usd,
        fba_fulfillment_fee_usd=money(amazon_fees.fba_fulfillment_fee_usd),
        storage_fee_usd=money(amazon_fees.storage_fee_usd_per_unit),
        inbound_placement_fee_usd=money(amazon_fees.inbound_placement_fee_usd),
        coupon_usd=money(amazon_fees.coupon_usd),
        ad_cost_usd=ad_cost_usd,
        return_loss_usd=return_loss_usd,
        fx_buffer_usd=fx_buffer_usd,
        total_cost_usd=total_cost_usd,
    )

    risk = assess_risk(
        product=product,
        supplier_offer=supplier_offer,
        market_listing=market_listing,
        duty_estimate=duty_estimate,
        assumptions=assumptions,
        net_margin=net_margin,
        roi=roi,
    )

    return ProfitAnalysis(
        product=product,
        supplier_offer=supplier_offer,
        market_listing=market_listing,
        duty_estimate=duty_estimate,
        assumptions=assumptions,
        cost_breakdown=cost_breakdown,
        net_profit_usd=net_profit_usd,
        net_margin=net_margin,
        roi=roi,
        risk=risk,
    )
