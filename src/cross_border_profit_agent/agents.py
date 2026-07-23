"""Phase 3: Multi-agent pipeline for cross-border profit analysis.

Each agent wraps existing domain logic into a composable step.
The PipelineOrchestrator chains them together and tracks context.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.csv_import import normalize_header, parse_csv
from cross_border_profit_agent.duty import estimate_duty
from cross_border_profit_agent.logistics_templates import estimate_logistics
from cross_border_profit_agent.matcher import match_products
from cross_border_profit_agent.models import (
    AmazonFees,
    BusinessAssumptions,
    DutyEstimate,
    LogisticsEstimate,
    MarketListing,
    Product,
    ProductMatch,
    ProfitAnalysis,
    SupplierOffer,
    to_plain_dict,
)
from cross_border_profit_agent.money import decimal, money
from cross_border_profit_agent.rates import get_rate_cny_per_usd_decimal

ASIN_RE = re.compile(r"(?:/dp/|/product/|ASIN=|\b)([A-Z0-9]{10})(?:\b|/)")
URL_1688_RE = re.compile(r"1688\.com|detail\.1688")
URL_AMAZON_RE = re.compile(r"amazon\.[a-z]{2,3}(?:\.[a-z]{2})?/")


@dataclass(slots=True)
class PipelineContext:
    raw_input: dict[str, Any] = field(default_factory=dict)
    product: Product | None = None
    supplier_offers: list[SupplierOffer] = field(default_factory=list)
    selected_supplier: SupplierOffer | None = None
    market_listing: MarketListing | None = None
    logistics: LogisticsEstimate | None = None
    duty_estimate: DutyEstimate | None = None
    product_match: ProductMatch | None = None
    amazon_fees: AmazonFees | None = None
    assumptions: BusinessAssumptions | None = None
    profit_analysis: ProfitAnalysis | None = None
    decision: dict[str, Any] | None = None
    logs: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class AgentResult:
    success: bool
    context_updates: dict[str, Any]
    message: str = ""
    errors: list[str] = field(default_factory=list)


class Agent:
    name: str
    description: str

    def run(self, ctx: PipelineContext) -> AgentResult:
        raise NotImplementedError


# ---------- Agent 1: Product Parser ----------

class ProductParserAgent(Agent):
    name = "product_parser"
    description = "Parse user input into a standardized Product object"

    def run(self, ctx: PipelineContext) -> AgentResult:
        raw = ctx.raw_input
        errors: list[str] = []

        title = raw.get("title", "").strip()
        if not title:
            errors.append("Missing product title")

        product = Product(
            title=title,
            category=raw.get("category", "unknown"),
            brand=raw.get("brand"),
            material=raw.get("material"),
            weight_g=_opt_decimal(raw.get("weight_g")),
            length_cm=_opt_decimal(raw.get("length_cm")),
            width_cm=_opt_decimal(raw.get("width_cm")),
            height_cm=_opt_decimal(raw.get("height_cm")),
            pack_quantity=int(raw.get("pack_quantity", 1)),
            source_url=raw.get("url") or raw.get("source_url"),
        )

        return AgentResult(
            success=not errors,
            context_updates={"product": product},
            message=f"Parsed product: {product.title}",
            errors=errors,
        )


# ---------- Agent 2: Supplier Search ----------

class SupplierSearchAgent(Agent):
    name = "supplier_search"
    description = "Search for Chinese supplier offers from CSV or manual input"

    def __init__(self, csv_paths: list[str] | None = None):
        self.csv_paths = csv_paths or []

    def run(self, ctx: PipelineContext) -> AgentResult:
        raw = ctx.raw_input
        offers: list[SupplierOffer] = []

        for path in self.csv_paths:
            try:
                rows = parse_csv(path)
                for row in rows:
                    offers.append(SupplierOffer(
                        source=Path(path).stem,
                        unit_price_cny=decimal(row["unit_price_cny"]),
                        moq=int(decimal(row.get("moq", 1))),
                        domestic_shipping_cny=decimal(row.get("domestic_shipping_cny", 0)),
                        packaging_cny_per_unit=decimal(row.get("packaging_cny_per_unit", 0)),
                        inspection_cny_per_unit=decimal(row.get("inspection_cny_per_unit", 0)),
                        supplier_score=_opt_decimal(row.get("supplier_score")),
                        url=row.get("url"),
                    ))
            except (FileNotFoundError, ValueError) as e:
                return AgentResult(
                    success=False,
                    context_updates={"supplier_offers": []},
                    errors=[f"CSV error: {e}"],
                )

        if not offers:
            manual = raw.get("supplier_offer") or raw.get("supplier")
            if manual:
                offer = SupplierOffer(
                    source=manual.get("source", "manual"),
                    unit_price_cny=decimal(manual["unit_price_cny"]),
                    moq=int(manual.get("moq", 1)),
                    domestic_shipping_cny=decimal(manual.get("domestic_shipping_cny", 0)),
                    packaging_cny_per_unit=decimal(manual.get("packaging_cny_per_unit", 0)),
                    inspection_cny_per_unit=decimal(manual.get("inspection_cny_per_unit", 0)),
                    supplier_score=_opt_decimal(manual.get("supplier_score")),
                    url=manual.get("url"),
                )
                offers = [offer]

        if not offers:
            return AgentResult(
                success=False,
                context_updates={"supplier_offers": []},
                errors=["No supplier offers found. Provide CSV file or manual supplier data."],
            )

        selected = offers[0]
        return AgentResult(
            success=True,
            context_updates={
                "supplier_offers": offers,
                "selected_supplier": selected,
            },
            message=f"Found {len(offers)} supplier offer(s), selected first (price={selected.unit_price_cny} CNY)",
        )


# ---------- Agent 3: Market Price ----------

class MarketPriceAgent(Agent):
    name = "market_price"
    description = "Get US market listing price and metrics"

    def run(self, ctx: PipelineContext) -> AgentResult:
        raw = ctx.raw_input
        errors: list[str] = []

        market_raw = raw.get("market_listing") or raw.get("market") or {}
        selling_price = _opt_decimal(market_raw.get("selling_price_usd"))
        if selling_price is None or selling_price <= 0:
            errors.append("Missing or invalid selling_price_usd")

        listing = MarketListing(
            platform=market_raw.get("platform", "Amazon"),
            selling_price_usd=selling_price or Decimal("0"),
            asin=market_raw.get("asin"),
            referral_fee_rate=decimal(market_raw.get("referral_fee_rate", 0.15)),
            estimated_monthly_sales=market_raw.get("estimated_monthly_sales"),
            review_count=market_raw.get("review_count"),
            rating=_opt_decimal(market_raw.get("rating")),
            bsr=market_raw.get("bsr"),
            url=market_raw.get("url"),
        )

        return AgentResult(
            success=not errors,
            context_updates={"market_listing": listing},
            message=f"Market price: ${listing.selling_price_usd} on {listing.platform}",
            errors=errors,
        )


# ---------- Agent 4: Product Matcher ----------

class ProductMatcherAgent(Agent):
    name = "product_matcher"
    description = "Score similarity between market and supplier products"

    def run(self, ctx: PipelineContext) -> AgentResult:
        product = ctx.product
        supplier = ctx.selected_supplier

        if not product:
            return AgentResult(
                success=False,
                context_updates={},
                errors=["No market product available for matching"],
            )

        supplier_product = Product(
            title=supplier.url or (product.title if supplier else "Unknown"),
            category=product.category,
            material=product.material,
            weight_g=product.weight_g,
            length_cm=product.length_cm,
            width_cm=product.width_cm,
            height_cm=product.height_cm,
        )
        if supplier and supplier.url:
            supplier_product.source_url = supplier.url

        match = match_products(product, supplier_product)

        return AgentResult(
            success=True,
            context_updates={"product_match": match},
            message=f"Match score: {match.match_score:.0%} ({match.match_level})",
        )


# ---------- Agent 5: Duty & Compliance ----------

class DutyComplianceAgent(Agent):
    name = "duty_compliance"
    description = "Estimate HS code, duty rates, and compliance risks"

    def run(self, ctx: PipelineContext) -> AgentResult:
        product = ctx.product
        if not product:
            return AgentResult(
                success=False,
                context_updates={},
                errors=["No product for duty estimation"],
            )

        duty = estimate_duty(product)

        return AgentResult(
            success=True,
            context_updates={"duty_estimate": duty},
            message=f"HS Code: {duty.hs_code or 'N/A'}, duty rate: {duty.duty_rate:.1%}, Section 301: {duty.section_301_rate:.0%}",
        )


# ---------- Agent 6: Cost Calculator ----------

class CostCalculatorAgent(Agent):
    name = "cost_calculator"
    description = "Calculate full landed cost, profit, margin, and ROI"

    def run(self, ctx: PipelineContext) -> AgentResult:
        errors: list[str] = []

        product = ctx.product
        supplier = ctx.selected_supplier
        market = ctx.market_listing
        duty = ctx.duty_estimate or DutyEstimate()
        fees = ctx.amazon_fees or AmazonFees()

        if not product:
            errors.append("No product")
        if not supplier:
            errors.append("No supplier offer")
        if not market:
            errors.append("No market listing")

        raw = ctx.raw_input
        log_raw = raw.get("logistics") or {}
        logistics = estimate_logistics(
            product_weight_g=product.weight_g if product else None,
            method=log_raw.get("method", "air"),
            quantity=int(raw.get("assumptions", {}).get("order_quantity", 100)),
            length_cm=product.length_cm if product else None,
            width_cm=product.width_cm if product else None,
            height_cm=product.height_cm if product else None,
        )

        assumptions_raw = raw.get("assumptions", {})
        exchange_rate = get_rate_cny_per_usd_decimal()
        assumptions = BusinessAssumptions(
            exchange_rate_cny_per_usd=decimal(assumptions_raw.get("exchange_rate_cny_per_usd", float(exchange_rate))),
            order_quantity=int(assumptions_raw.get("order_quantity", 100)),
            ad_cost_rate=decimal(assumptions_raw.get("ad_cost_rate", 0.12)),
            return_loss_rate=decimal(assumptions_raw.get("return_loss_rate", 0.05)),
            fx_buffer_rate=decimal(assumptions_raw.get("fx_buffer_rate", 0.02)),
            min_net_margin=decimal(assumptions_raw.get("min_net_margin", 0.25)),
            min_roi=decimal(assumptions_raw.get("min_roi", 0.50)),
        )

        if errors:
            return AgentResult(success=False, context_updates={}, errors=errors)

        try:
            analysis = analyze_profit(
                product=product,
                supplier_offer=supplier,
                market_listing=market,
                logistics=logistics,
                duty_estimate=duty,
                amazon_fees=fees,
                assumptions=assumptions,
            )
        except (ValueError, ZeroDivisionError) as e:
            return AgentResult(
                success=False,
                context_updates={},
                errors=[f"Calculation failed: {e}"],
            )

        return AgentResult(
            success=True,
            context_updates={
                "logistics": logistics,
                "assumptions": assumptions,
                "profit_analysis": analysis,
            },
            message=f"Net margin: {analysis.net_margin:.2%}, ROI: {analysis.roi:.2%}",
        )


# ---------- Agent 7: Decision ----------

class DecisionAgent(Agent):
    name = "decision"
    description = "Generate final recommendation based on all analysis results"

    def run(self, ctx: PipelineContext) -> AgentResult:
        analysis = ctx.profit_analysis
        if not analysis:
            return AgentResult(
                success=False,
                context_updates={},
                errors=["No profit analysis to base decision on"],
            )

        decision = {
            "product_title": analysis.product.title,
            "selling_price_usd": float(analysis.market_listing.selling_price_usd),
            "total_cost_usd": float(analysis.cost_breakdown.total_cost_usd),
            "net_profit_usd": float(analysis.net_profit_usd),
            "net_margin": float(analysis.net_margin),
            "roi": float(analysis.roi),
            "match_score": float(ctx.product_match.match_score) if ctx.product_match else None,
            "match_level": ctx.product_match.match_level if ctx.product_match else None,
            "risk_score": analysis.risk.score,
            "risk_level": analysis.risk.level,
            "recommendation": analysis.risk.recommendation,
            "recommendation_label": _recommendation_label(analysis.risk.recommendation),
            "reasons": analysis.risk.reasons,
            "manual_checks": analysis.risk.manual_checks,
        }

        return AgentResult(
            success=True,
            context_updates={"decision": decision},
            message=f"Recommendation: {decision['recommendation_label']} (score={decision['risk_score']}/100)",
        )


# ---------- Orchestrator ----------

class PipelineOrchestrator:
    def __init__(self, agents: list[Agent] | None = None):
        self.agents = agents or _default_pipeline()

    def run(self, raw_input: dict[str, Any], csv_paths: list[str] | None = None) -> PipelineContext:
        ctx = PipelineContext(raw_input=raw_input)
        ctx.logs.append({"agent": "orchestrator", "message": f"Starting pipeline with {len(self.agents)} agents"})

        for agent in self.agents:
            if isinstance(agent, SupplierSearchAgent) and csv_paths:
                agent.csv_paths = csv_paths

            result = agent.run(ctx)
            for key, value in result.context_updates.items():
                if hasattr(ctx, key):
                    setattr(ctx, key, value)

            ctx.logs.append({
                "agent": agent.name,
                "success": result.success,
                "message": result.message,
                "errors": result.errors,
            })

            if not result.success:
                ctx.logs.append({
                    "agent": "orchestrator",
                    "message": f"Pipeline halted at agent '{agent.name}' due to errors",
                })
                break

        return ctx

    def list_agents(self) -> list[dict[str, str]]:
        return [{"name": a.name, "description": a.description} for a in self.agents]


def _default_pipeline() -> list[Agent]:
    return [
        ProductParserAgent(),
        SupplierSearchAgent(),
        MarketPriceAgent(),
        ProductMatcherAgent(),
        DutyComplianceAgent(),
        CostCalculatorAgent(),
        DecisionAgent(),
    ]


def _recommendation_label(code: str) -> str:
    labels = {
        "priority_follow_up": "重点跟进",
        "small_batch_test": "小批量测试",
        "watch_carefully": "谨慎观察",
        "not_recommended": "不建议做",
    }
    return labels.get(code, code)


def _opt_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        return decimal(value)
    except (ValueError, TypeError):
        return None


def run_pipeline(
    raw_input: dict[str, Any],
    csv_paths: list[str] | None = None,
) -> dict[str, Any]:
    orchestrator = PipelineOrchestrator()
    ctx = orchestrator.run(raw_input, csv_paths=csv_paths)
    return {
        "success": ctx.profit_analysis is not None,
        "decision": to_plain_dict(ctx.decision) if ctx.decision else None,
        "product": to_plain_dict(ctx.product) if ctx.product else None,
        "supplier": to_plain_dict(ctx.selected_supplier) if ctx.selected_supplier else None,
        "market": to_plain_dict(ctx.market_listing) if ctx.market_listing else None,
        "match": to_plain_dict(ctx.product_match) if ctx.product_match else None,
        "duty": to_plain_dict(ctx.duty_estimate) if ctx.duty_estimate else None,
        "analysis": to_plain_dict(ctx.profit_analysis) if ctx.profit_analysis else None,
        "logs": ctx.logs,
    }