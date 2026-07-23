"""Keepa API wrapper for Amazon price history and market data.

Requires a Keepa API key set via KEEPA_API_KEY env var.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cross_border_profit_agent.money import decimal, money


KEEPA_API_BASE = "https://api.keepa.com"


@dataclass(slots=True)
class KeepaProduct:
    asin: str
    title: str | None = None
    brand: str | None = None
    category: str | None = None
    current_price_usd: Decimal | None = None
    buybox_price_usd: Decimal | None = None
    sales_rank: int | None = None
    sales_rank_30_days: int | None = None
    review_count: int | None = None
    rating: Decimal | None = None
    monthly_sold: int | None = None
    fba_fee_usd: Decimal | None = None
    referral_fee_pct: Decimal | None = None
    weight_g: Decimal | None = None
    length_cm: Decimal | None = None
    width_cm: Decimal | None = None
    height_cm: Decimal | None = None
    data_collected: str | None = None


@dataclass(slots=True)
class KeepaPricePoint:
    timestamp: int
    price: Decimal


@dataclass(slots=True)
class KeepaAnalysis:
    product: KeepaProduct
    price_history_90d: list[KeepaPricePoint] = field(default_factory=list)
    price_min_90d: Decimal | None = None
    price_max_90d: Decimal | None = None
    price_avg_90d: Decimal | None = None
    price_trend: str = "stable"


def _api_key() -> str:
    key = os.environ.get("KEEPA_API_KEY", "")
    if not key:
        raise ValueError(
            "KEEPA_API_KEY environment variable not set. "
            "Get a free key at https://keepa.com/"
        )
    return key


def _request(endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
    params["key"] = _api_key()
    url = f"{KEEPA_API_BASE}/{endpoint}?{urlencode(params)}"
    req = Request(url, headers={"User-Agent": "cross-border-profit-agent/0.1"})
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except URLError as e:
        raise ConnectionError(f"Keepa API request failed: {e}") from e


def fetch_product(asin: str, domain: str = "amazon.com") -> KeepaProduct:
    data = _request("product", {"asin": asin, "domain": domain})
    products = data.get("products", [])
    if not products:
        raise ValueError(f"ASIN {asin} not found on Keepa")

    raw = products[0]
    titles = raw.get("title", {})
    title = titles.get(domain.replace(".", "")) if isinstance(titles, dict) else str(titles)

    return KeepaProduct(
        asin=asin,
        title=title,
        brand=raw.get("brand"),
        category=raw.get("categoryTree", [{}])[0].get("name") if raw.get("categoryTree") else None,
        current_price_usd=_extract_price(raw, "live"),
        buybox_price_usd=_extract_price(raw, "buybox"),
        sales_rank=raw.get("salesRankCurrent"),
        sales_rank_30_days=raw.get("salesRank30"),
        review_count=raw.get("reviewCount"),
        rating=decimal(raw.get("rating", {}).get("star", 0)) if raw.get("rating") else None,
        fba_fee_usd=_extract_price(raw, "fbaFee"),
        referral_fee_pct=decimal(raw.get("referralFeePercent", 0)) if raw.get("referralFeePercent") else None,
    )


def _extract_price(raw: dict[str, Any], field: str) -> Decimal | None:
    data = raw.get(field)
    if isinstance(data, list) and len(data) >= 2:
        return money(Decimal(str(data[0])) / Decimal("100"))
    if isinstance(data, (int, float)):
        return money(Decimal(str(data)) / Decimal("100"))
    return None


def fetch_price_history(asin: str, domain: str = "amazon.com") -> KeepaAnalysis:
    product = fetch_product(asin, domain)
    data = _request("product", {"asin": asin, "domain": domain})
    products = data.get("products", [])
    if not products:
        raise ValueError(f"No data for ASIN {asin}")

    raw = products[0]
    now = int(time.time())
    cutoff_90d = now - 90 * 86400

    csv_data = raw.get("data", {})
    prices = csv_data.get("AMAZON", [])
    points: list[KeepaPricePoint] = []
    for i in range(0, len(prices) - 1, 2):
        ts = prices[i]
        if ts >= cutoff_90d:
            points.append(KeepaPricePoint(timestamp=ts, price=money(Decimal(str(prices[i + 1])) / Decimal("100"))))

    values = [p.price for p in points if p.price > 0]
    if values:
        price_min = min(values)
        price_max = max(values)
        price_avg = sum(values, Decimal("0")) / Decimal(len(values))
        trend = _determine_trend(values)
    else:
        price_min = price_max = price_avg = None
        trend = "unknown"

    return KeepaAnalysis(
        product=product,
        price_history_90d=points,
        price_min_90d=price_min,
        price_max_90d=price_max,
        price_avg_90d=price_avg,
        price_trend=trend,
    )


def _determine_trend(prices: list[Decimal]) -> str:
    if len(prices) < 10:
        return "stable"
    first_half = prices[: len(prices) // 2]
    second_half = prices[len(prices) // 2 :]
    avg_first = sum(first_half, Decimal("0")) / Decimal(len(first_half))
    avg_second = sum(second_half, Decimal("0")) / Decimal(len(second_half))
    diff = (avg_second - avg_first) / avg_first
    if diff > Decimal("0.05"):
        return "rising"
    if diff < Decimal("-0.05"):
        return "falling"
    return "stable"