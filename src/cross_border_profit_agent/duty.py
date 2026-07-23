"""HTS classification and duty estimate rules.

These rules are screening estimates only. Always verify with official HTS
before importing.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from cross_border_profit_agent.models import DutyEstimate, Product


HS_RULES: list[dict[str, Any]] = [
    {
        "keywords": ["silicone", "kitchen", "food", "dish", "baking", "mat", "trivet"],
        "hs_code": "3924.10.4000",
        "duty_rate": Decimal("0.034"),
        "confidence": Decimal("0.55"),
        "category": ["Kitchen"],
        "notes": [
            "Screening: plastic/silicone kitchenware",
            "Verify FDA food-contact compliance",
        ],
    },
    {
        "keywords": ["cotton", "textile", "towel", "fabric", "linen", "cloth", "rag"],
        "hs_code": "6302.91.0005",
        "duty_rate": Decimal("0.067"),
        "confidence": Decimal("0.45"),
        "category": ["Kitchen", "Home"],
        "notes": [
            "Textile duty varies by fiber blend and weave",
            "Verify cotton vs synthetic composition",
        ],
    },
    {
        "keywords": ["bamboo", "wood", "cutting", "board", "wooden"],
        "hs_code": "4419.11.0000",
        "duty_rate": Decimal("0.033"),
        "confidence": Decimal("0.50"),
        "category": ["Kitchen", "Home"],
        "notes": [
            "Bamboo products may qualify for reduced duty",
            "Verify wood species and treatment",
        ],
    },
    {
        "keywords": ["led", "light", "lamp", "bulb", "照明"],
        "hs_code": "9405.19.0000",
        "duty_rate": Decimal("0.036"),
        "confidence": Decimal("0.45"),
        "category": ["Lighting", "Electronics"],
        "notes": [
            "LED lights may need FCC and energy compliance",
            "Verify if built-in battery changes classification",
        ],
    },
    {
        "keywords": ["battery", "electronic", "usb", "cable", "charger", "power"],
        "hs_code": "8507.60.0010",
        "duty_rate": Decimal("0.028"),
        "confidence": Decimal("0.40"),
        "category": ["Electronics"],
        "notes": [
            "Electronics need manual HTS verification",
            "FCC, UL, and battery transport restrictions apply",
        ],
    },
    {
        "keywords": ["pet", "dog", "cat", "grooming", "宠物"],
        "hs_code": "4201.00.0000",
        "duty_rate": Decimal("0.025"),
        "confidence": Decimal("0.40"),
        "category": ["Pets"],
        "notes": [
            "Pet product classifications vary by material",
            "Verify if any electronic components",
        ],
    },
    {
        "keywords": ["yoga", "mat", "tpe", "exercise", "fitness", "sport"],
        "hs_code": "9506.91.0000",
        "duty_rate": Decimal("0.046"),
        "confidence": Decimal("0.45"),
        "category": ["Sports"],
        "notes": [
            "Sports equipment HTS varies by specific item",
            "Verify material for duty rate optimization",
        ],
    },
    {
        "keywords": ["glass", "jar", "bottle", "container", "storage"],
        "hs_code": "7010.90.5000",
        "duty_rate": Decimal("0.03"),
        "confidence": Decimal("0.50"),
        "category": ["Kitchen", "Home"],
        "notes": [
            "Glass products need careful packaging for shipping",
            "Verify if lid material changes classification",
        ],
    },
    {
        "keywords": ["magnetic", "magnet", "phone", "stand", "holder"],
        "hs_code": "8505.11.0000",
        "duty_rate": Decimal("0.028"),
        "confidence": Decimal("0.35"),
        "category": ["Electronics"],
        "notes": [
            "Magnetic products may have shipping restrictions",
            "Verify if combined with electronic components",
        ],
    },
    {
        "keywords": ["baby", "bib", "infant", "children", "child", "婴幼儿"],
        "hs_code": "3924.90.1000",
        "duty_rate": Decimal("0.034"),
        "confidence": Decimal("0.45"),
        "category": ["Baby", "Kids"],
        "notes": [
            "Baby products require CPSIA compliance",
            "Verify material safety and labeling",
        ],
    },
    {
        "keywords": ["cosmetic", "makeup", "brush", "sponge", "化妆"],
        "hs_code": "9603.29.0000",
        "duty_rate": Decimal("0.036"),
        "confidence": Decimal("0.40"),
        "category": ["Beauty"],
        "notes": [
            "Cosmetic accessories need FDA/MoCRA review",
            "Verify if any cosmetic residues present",
        ],
    },
    {
        "keywords": ["paper", "card", "notebook", "journal", "stationery"],
        "hs_code": "4820.10.0000",
        "duty_rate": Decimal("0.008"),
        "confidence": Decimal("0.60"),
        "category": ["Office", "Stationery"],
        "notes": [
            "Paper products generally have low duty rates",
            "Verify recycled content certifications",
        ],
    },
    {
        "keywords": ["ceramic", "porcelain", "pottery", "mug", "plate", "bowl"],
        "hs_code": "6911.10.0000",
        "duty_rate": Decimal("0.12"),
        "confidence": Decimal("0.50"),
        "category": ["Kitchen", "Home"],
        "notes": [
            "Ceramic tableware has higher duty rates",
            "Verify food-safe glaze compliance",
        ],
    },
    {
        "keywords": ["tool", "wrench", "screwdriver", "hammer", "pliers", "drill"],
        "hs_code": "8204.11.0000",
        "duty_rate": Decimal("0.08"),
        "confidence": Decimal("0.45"),
        "category": ["Tools"],
        "notes": [
            "Hand tool duty varies by material and type",
            "Electric tools fall under different HTS",
        ],
    },
    {
        "keywords": ["bag", "backpack", "luggage", "travel", "suitcase"],
        "hs_code": "4202.12.0000",
        "duty_rate": Decimal("0.08"),
        "confidence": Decimal("0.45"),
        "category": ["Travel", "Accessories"],
        "notes": [
            "Bag duty depends on outer material",
            "Leather vs textile vs plastic matters",
        ],
    },
]


def estimate_duty(product: Product, country_of_origin: str = "CN") -> DutyEstimate:
    text = " ".join(
        value.lower()
        for value in [product.title, product.category, product.material or ""]
    )

    section_301 = Decimal("0.25") if country_of_origin.upper() == "CN" else Decimal("0")

    best: dict[str, Any] | None = None
    best_match_count = 0

    for rule in HS_RULES:
        match_count = sum(1 for kw in rule["keywords"] if kw in text)
        cat_match = rule.get("category", [])
        cat_ok = not cat_match or any(c.lower() in text for c in cat_match)

        if match_count > 0 and cat_ok and match_count > best_match_count:
            best = rule
            best_match_count = match_count

    if best and best_match_count >= 2:
        return DutyEstimate(
            hs_code=best["hs_code"],
            duty_rate=best["duty_rate"],
            section_301_rate=section_301,
            confidence=best["confidence"],
            notes=best["notes"],
        )

    if best and best_match_count == 1:
        return DutyEstimate(
            hs_code=best["hs_code"],
            duty_rate=best["duty_rate"],
            section_301_rate=section_301,
            confidence=max(Decimal("0.30"), best["confidence"] - Decimal("0.10")),
            notes=best["notes"] + ["Low confidence — only partial keyword match."],
        )

    return DutyEstimate(
        hs_code=None,
        duty_rate=Decimal("0"),
        section_301_rate=section_301,
        confidence=Decimal("0.20"),
        notes=["No matching screening rule. Manual HTS classification required."],
    )


def list_hs_rules() -> list[dict[str, Any]]:
    return [
        {
            "hs_code": r["hs_code"],
            "keywords": r["keywords"],
            "duty_rate": float(r["duty_rate"]),
            "categories": r.get("category", []),
        }
        for r in HS_RULES
    ]