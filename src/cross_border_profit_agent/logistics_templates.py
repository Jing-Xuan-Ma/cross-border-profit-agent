"""Logistics cost templates for air, sea, and express shipping.

Estimates are based on weight or dimensional weight (whichever is greater),
using typical China-to-US carrier rates.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from cross_border_profit_agent.models import LogisticsEstimate
from cross_border_profit_agent.money import decimal, money


@dataclass(slots=True)
class LogisticsTemplate:
    name: str
    description: str
    rate_per_kg_usd: Decimal
    min_charge_usd: Decimal
    insurance_rate: Decimal
    customs_clearance_usd: Decimal
    us_local_delivery_usd_per_kg: Decimal
    transit_days: str


TEMPLATES: dict[str, LogisticsTemplate] = {
    "air": LogisticsTemplate(
        name="air",
        description="Air freight (5-8 days)",
        rate_per_kg_usd=Decimal("5.50"),
        min_charge_usd=Decimal("15.00"),
        insurance_rate=Decimal("0.005"),
        customs_clearance_usd=Decimal("0.20"),
        us_local_delivery_usd_per_kg=Decimal("0.30"),
        transit_days="5-8",
    ),
    "sea": LogisticsTemplate(
        name="sea",
        description="Sea freight LCL (25-35 days)",
        rate_per_kg_usd=Decimal("1.80"),
        min_charge_usd=Decimal("30.00"),
        insurance_rate=Decimal("0.003"),
        customs_clearance_usd=Decimal("0.15"),
        us_local_delivery_usd_per_kg=Decimal("0.20"),
        transit_days="25-35",
    ),
    "express": LogisticsTemplate(
        name="express",
        description="International express (3-5 days)",
        rate_per_kg_usd=Decimal("9.00"),
        min_charge_usd=Decimal("25.00"),
        insurance_rate=Decimal("0.008"),
        customs_clearance_usd=Decimal("0.30"),
        us_local_delivery_usd_per_kg=Decimal("0.50"),
        transit_days="3-5",
    ),
    "sea_fast": LogisticsTemplate(
        name="sea_fast",
        description="Sea freight express (12-18 days)",
        rate_per_kg_usd=Decimal("3.50"),
        min_charge_usd=Decimal("20.00"),
        insurance_rate=Decimal("0.004"),
        customs_clearance_usd=Decimal("0.20"),
        us_local_delivery_usd_per_kg=Decimal("0.25"),
        transit_days="12-18",
    ),
}


def estimate_logistics(
    product_weight_g: Decimal | None,
    method: str = "air",
    quantity: int = 1,
    length_cm: Decimal | None = None,
    width_cm: Decimal | None = None,
    height_cm: Decimal | None = None,
) -> LogisticsEstimate:
    template = TEMPLATES.get(method)
    if template is None:
        raise ValueError(f"Unknown logistics method: {method}. Available: {list(TEMPLATES.keys())}")

    actual_weight_kg = Decimal("0.50")
    if product_weight_g is not None:
        actual_weight_kg = max(Decimal("0.05"), decimal(product_weight_g) / Decimal("1000"))

    dim_weight_kg = Decimal("0")
    if length_cm and width_cm and height_cm:
        dim_weight_kg = (
            decimal(length_cm) * decimal(width_cm) * decimal(height_cm)
        ) / Decimal("5000")

    chargeable_weight_kg = max(actual_weight_kg, dim_weight_kg)
    chargeable_weight_kg = max(chargeable_weight_kg, Decimal("0.05"))

    base_freight = chargeable_weight_kg * template.rate_per_kg_usd
    total_freight = money(max(base_freight, template.min_charge_usd))

    insurance = money(total_freight * template.insurance_rate)
    local_delivery = money(chargeable_weight_kg * template.us_local_delivery_usd_per_kg)

    return LogisticsEstimate(
        international_freight_usd_per_unit=total_freight,
        insurance_usd_per_unit=insurance,
        customs_clearance_usd_per_unit=template.customs_clearance_usd,
        us_local_delivery_usd_per_unit=local_delivery,
        method=method,
    )


def list_methods() -> list[dict[str, str]]:
    return [
        {"name": t.name, "description": t.description, "transit_days": t.transit_days}
        for t in TEMPLATES.values()
    ]