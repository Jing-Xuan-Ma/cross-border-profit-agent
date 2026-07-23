"""Conservative product matching helpers.

This module does not decide that two products are definitely identical. It only
produces a similarity score and a list of fields that still need manual review.
"""

from __future__ import annotations

import re
from decimal import Decimal

from cross_border_profit_agent.models import Product, ProductMatch


TOKEN_RE = re.compile(r"[a-z0-9]+")


def match_products(market_product: Product, supplier_product: Product) -> ProductMatch:
    score = Decimal("0")
    uncertain_fields: list[str] = []
    reasons: list[str] = []

    title_score = _token_similarity(market_product.title, supplier_product.title)
    score += title_score * Decimal("0.35")
    reasons.append(f"title similarity {title_score:.0%}")

    if _same_text(market_product.material, supplier_product.material):
        score += Decimal("0.20")
        reasons.append("material appears consistent")
    else:
        uncertain_fields.append("material")

    dimension_score = _dimension_similarity(market_product, supplier_product)
    score += dimension_score * Decimal("0.25")
    if dimension_score >= Decimal("0.80"):
        reasons.append("dimensions are close")
    else:
        uncertain_fields.append("dimensions")

    if market_product.pack_quantity == supplier_product.pack_quantity:
        score += Decimal("0.10")
        reasons.append("pack quantity matches")
    else:
        uncertain_fields.append("pack_quantity")

    if _same_text(market_product.brand, supplier_product.brand):
        score += Decimal("0.10")
        reasons.append("brand field is consistent")
    elif market_product.brand or supplier_product.brand:
        uncertain_fields.append("brand")
    else:
        score += Decimal("0.05")
        reasons.append("both products appear unbranded")

    score = min(Decimal("1"), score.quantize(Decimal("0.0001")))
    if score >= Decimal("0.85"):
        level = "high"
    elif score >= Decimal("0.65"):
        level = "medium"
    else:
        level = "low"

    return ProductMatch(
        match_score=score,
        match_level=level,
        reason="; ".join(reasons),
        uncertain_fields=uncertain_fields,
    )


def _token_similarity(left: str, right: str) -> Decimal:
    left_tokens = set(TOKEN_RE.findall(left.lower()))
    right_tokens = set(TOKEN_RE.findall(right.lower()))
    if not left_tokens or not right_tokens:
        return Decimal("0")
    return Decimal(len(left_tokens & right_tokens)) / Decimal(len(left_tokens | right_tokens))


def _same_text(left: str | None, right: str | None) -> bool:
    if not left and not right:
        return True
    if not left or not right:
        return False
    return left.strip().lower() == right.strip().lower()


def _dimension_similarity(left: Product, right: Product) -> Decimal:
    pairs = [
        (left.length_cm, right.length_cm),
        (left.width_cm, right.width_cm),
        (left.height_cm, right.height_cm),
        (left.weight_g, right.weight_g),
    ]
    available = [(a, b) for a, b in pairs if a is not None and b is not None]
    if not available:
        return Decimal("0")

    scores = []
    for left_value, right_value in available:
        larger = max(left_value, right_value)
        smaller = min(left_value, right_value)
        if larger <= 0:
            scores.append(Decimal("0"))
        else:
            scores.append(smaller / larger)
    return (sum(scores, Decimal("0")) / Decimal(len(scores))).quantize(Decimal("0.0001"))
