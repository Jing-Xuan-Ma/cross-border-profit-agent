"""Batch analysis for multiple product-supplier pairs."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.csv_import import parse_csv, supplier_offers_from_csv
from cross_border_profit_agent.models import (
    AmazonFees,
    BusinessAssumptions,
    DutyEstimate,
    LogisticsEstimate,
    MarketListing,
    Product,
    ProfitAnalysis,
    SupplierOffer,
    to_plain_dict,
)


@dataclass(slots=True)
class BatchInputRow:
    product: Product
    supplier_offer: SupplierOffer
    market_listing: MarketListing | None = None
    logistics: LogisticsEstimate | None = None
    duty_estimate: DutyEstimate | None = None
    amazon_fees: AmazonFees | None = None
    assumptions: BusinessAssumptions | None = None


@dataclass(slots=True)
class BatchResult:
    rows: list[ProfitAnalysis]
    summary: BatchSummary


@dataclass(slots=True)
class BatchSummary:
    total: int
    passed: int
    failed: int
    avg_net_margin: Decimal
    avg_roi: Decimal
    top_opportunities: list[ProfitAnalysis]


def run_batch(inputs: list[BatchInputRow]) -> BatchResult:
    results: list[ProfitAnalysis] = []
    for inp in inputs:
        try:
            analysis = analyze_profit(
                product=inp.product,
                supplier_offer=inp.supplier_offer,
                market_listing=inp.market_listing or MarketListing(
                    platform="manual", selling_price_usd=Decimal("0")
                ),
                logistics=inp.logistics or LogisticsEstimate(
                    international_freight_usd_per_unit=Decimal("0")
                ),
                duty_estimate=inp.duty_estimate,
                amazon_fees=inp.amazon_fees,
                assumptions=inp.assumptions,
            )
            results.append(analysis)
        except (ValueError, ZeroDivisionError) as e:
            continue

    passed = [r for r in results if r.net_profit_usd > 0]
    total_margin = sum(r.net_margin for r in results) if results else Decimal("0")
    total_roi = sum(r.roi for r in results) if results else Decimal("0")
    n = len(results) or 1

    sorted_by_margin = sorted(results, key=lambda r: r.net_margin, reverse=True)
    top = sorted_by_margin[:5]

    return BatchResult(
        rows=results,
        summary=BatchSummary(
            total=len(results),
            passed=len(passed),
            failed=len(inputs) - len(results),
            avg_net_margin=(total_margin / Decimal(n)).quantize(Decimal("0.0001")),
            avg_roi=(total_roi / Decimal(n)).quantize(Decimal("0.0001")),
            top_opportunities=top,
        ),
    )


def batch_from_csv(
    csv_path: str,
    default_selling_price_usd: Decimal = Decimal("0"),
    default_referral_fee_rate: Decimal = Decimal("0.15"),
    default_freight_usd: Decimal = Decimal("1.50"),
    exchange_rate: Decimal = Decimal("7.20"),
    order_qty: int = 100,
    ad_cost_rate: Decimal = Decimal("0.12"),
    return_loss_rate: Decimal = Decimal("0.05"),
) -> BatchResult:
    rows = parse_csv(csv_path)
    inputs: list[BatchInputRow] = []

    for row in rows:
        product = Product(
            title=row["title"],
            category=row.get("category", "unknown"),
            material=row.get("material"),
        )

        supplier_offer = SupplierOffer(
            source=row.get("source", "csv"),
            unit_price_cny=Decimal(str(row["unit_price_cny"])),
            moq=int(Decimal(str(row.get("moq", 1)))),
            domestic_shipping_cny=Decimal(str(row.get("domestic_shipping_cny", 0))),
            packaging_cny_per_unit=Decimal(str(row.get("packaging_cny_per_unit", 0))),
            inspection_cny_per_unit=Decimal(str(row.get("inspection_cny_per_unit", 0))),
            url=row.get("url"),
        )

        market = MarketListing(
            platform="Amazon",
            selling_price_usd=default_selling_price_usd,
            referral_fee_rate=default_referral_fee_rate,
        )
        logistics = LogisticsEstimate(
            international_freight_usd_per_unit=default_freight_usd,
        )
        assumptions = BusinessAssumptions(
            exchange_rate_cny_per_usd=exchange_rate,
            order_quantity=order_qty,
            ad_cost_rate=ad_cost_rate,
            return_loss_rate=return_loss_rate,
        )

        inputs.append(BatchInputRow(
            product=product,
            supplier_offer=supplier_offer,
            market_listing=market,
            logistics=logistics,
            assumptions=assumptions,
        ))

    return run_batch(inputs)