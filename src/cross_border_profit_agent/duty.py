"""Early HS code and duty estimate rules.

These rules are placeholders for the future HTS lookup workflow. They should be
treated as screening estimates only.
"""

from __future__ import annotations

from decimal import Decimal

from cross_border_profit_agent.models import DutyEstimate, Product


def estimate_duty(product: Product, country_of_origin: str = "CN") -> DutyEstimate:
    text = " ".join(
        value.lower()
        for value in [product.title, product.category, product.material or ""]
    )

    section_301 = Decimal("0.25") if country_of_origin.upper() == "CN" else Decimal("0")

    if "silicone" in text and ("kitchen" in text or "food" in text or "dish" in text):
        return DutyEstimate(
            hs_code="3924.10.4000",
            duty_rate=Decimal("0.034"),
            section_301_rate=section_301,
            confidence=Decimal("0.55"),
            notes=[
                "Screening estimate for plastic/silicone kitchenware.",
                "Verify HTS classification, FDA food-contact requirements, and Section 301 applicability.",
            ],
        )

    if "textile" in text or "fabric" in text or "cotton" in text:
        return DutyEstimate(
            hs_code=None,
            duty_rate=Decimal("0.10"),
            section_301_rate=section_301,
            confidence=Decimal("0.30"),
            notes=["Textile classifications vary widely by material and construction."],
        )

    if "battery" in text or "electronic" in text or "usb" in text:
        return DutyEstimate(
            hs_code=None,
            duty_rate=Decimal("0.05"),
            section_301_rate=section_301,
            confidence=Decimal("0.25"),
            notes=["Electronics need manual HTS, FCC, battery, and logistics checks."],
        )

    return DutyEstimate(
        hs_code=None,
        duty_rate=Decimal("0"),
        section_301_rate=section_301,
        confidence=Decimal("0.20"),
        notes=["No matching screening rule. Manual HTS classification required."],
    )
