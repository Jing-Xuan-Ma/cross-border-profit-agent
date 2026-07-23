"""Money helpers used by the MVP calculator."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any


CENT = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")


def decimal(value: Any) -> Decimal:
    """Convert user-provided numeric values without inheriting float precision noise."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def money(value: Any) -> Decimal:
    return decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def rate(value: Any) -> Decimal:
    return decimal(value).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)


def cny_to_usd(amount_cny: Any, exchange_rate_cny_per_usd: Any) -> Decimal:
    exchange_rate = decimal(exchange_rate_cny_per_usd)
    if exchange_rate <= 0:
        raise ValueError("exchange_rate_cny_per_usd must be greater than 0")
    return money(decimal(amount_cny) / exchange_rate)
