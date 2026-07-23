"""FastAPI application skeleton for the cross-border profit agent."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel

from cross_border_profit_agent.agents import PipelineOrchestrator, run_pipeline
from cross_border_profit_agent.batch import BatchInputRow, run_batch
from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.csv_import import parse_csv
from cross_border_profit_agent.duty import estimate_duty, list_hs_rules
from cross_border_profit_agent.export import export_to_csv
from cross_border_profit_agent.logistics_templates import estimate_logistics, list_methods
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
from cross_border_profit_agent.money import decimal
from cross_border_profit_agent.monitoring import build_watch_rule, evaluate_watch_rule
from cross_border_profit_agent.rates import get_rate_cny_per_usd

app = FastAPI(
    title="Cross-Border Profit Agent",
    description="China-to-US product sourcing profit analysis API",
    version="0.1.0",
)

class AnalysisRequest(BaseModel):
    product: dict[str, Any]
    supplier_offer: dict[str, Any]
    market_listing: dict[str, Any]
    logistics: dict[str, Any]
    duty_estimate: dict[str, Any] | None = None
    amazon_fees: dict[str, Any] | None = None
    assumptions: dict[str, Any] | None = None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(req: AnalysisRequest) -> dict[str, Any]:
    try:
        product = Product(**req.product)
        supplier_offer = SupplierOffer(**req.supplier_offer)
        market_listing = MarketListing(**req.market_listing)
        logistics = LogisticsEstimate(**req.logistics)
        duty = DutyEstimate(**(req.duty_estimate or {}))
        fees = AmazonFees(**(req.amazon_fees or {}))
        assumptions = BusinessAssumptions(**(req.assumptions or {}))

        result = analyze_profit(
            product=product,
            supplier_offer=supplier_offer,
            market_listing=market_listing,
            logistics=logistics,
            duty_estimate=duty,
            amazon_fees=fees,
            assumptions=assumptions,
        )
        return to_plain_dict(result)
    except (ValueError, KeyError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/analyze/csv")
async def analyze_csv(file: UploadFile, default_price: float = 12.99) -> dict[str, Any]:
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()
    tmp = Path("_upload_temp.csv")
    tmp.write_bytes(content)
    try:
        rows = parse_csv(str(tmp))
        inputs: list[BatchInputRow] = []
        for row in rows:
            product = Product(title=row["title"], category=row.get("category", "unknown"))
            supplier_offer = SupplierOffer(
                source="csv",
                unit_price_cny=Decimal(str(row["unit_price_cny"])),
                moq=int(Decimal(str(row.get("moq", 1)))),
            )
            market_listing = MarketListing(
                platform="Amazon",
                selling_price_usd=Decimal(str(default_price)),
            )
            logistics = LogisticsEstimate(international_freight_usd_per_unit=Decimal("1.50"))
            inputs.append(BatchInputRow(
                product=product,
                supplier_offer=supplier_offer,
                market_listing=market_listing,
                logistics=logistics,
            ))
        result = run_batch(inputs)
        return {
            "summary": {
                "total": result.summary.total,
                "passed": result.summary.passed,
                "failed": result.summary.failed,
                "avg_net_margin": float(result.summary.avg_net_margin),
                "avg_roi": float(result.summary.avg_roi),
            },
            "results": [to_plain_dict(r) for r in result.rows],
        }
    finally:
        if tmp.exists():
            tmp.unlink()


class DutyLookupRequest(BaseModel):
    title: str
    category: str = "unknown"
    material: str | None = None
    country_of_origin: str = "CN"


class LogisticsRequest(BaseModel):
    weight_g: float | None = None
    method: str = "air"
    quantity: int = 1
    length_cm: float | None = None
    width_cm: float | None = None
    height_cm: float | None = None


@app.get("/rate")
async def rate(refresh: bool = False):
    rate_info = get_rate_cny_per_usd(force_refresh=refresh)
    return {
        "rate": float(rate_info.rate),
        "source": rate_info.source,
        "cached": rate_info.cached,
    }


@app.post("/duty/lookup")
async def duty_lookup(req: DutyLookupRequest) -> dict[str, Any]:
    product = Product(title=req.title, category=req.category, material=req.material)
    return to_plain_dict(estimate_duty(product, country_of_origin=req.country_of_origin))


@app.get("/duty/rules")
async def duty_rules():
    return list_hs_rules()


@app.post("/logistics/estimate")
async def logistics_estimate(req: LogisticsRequest) -> dict[str, Any]:
    estimate = estimate_logistics(
        product_weight_g=decimal(req.weight_g) if req.weight_g else None,
        method=req.method,
        quantity=req.quantity,
        length_cm=decimal(req.length_cm) if req.length_cm else None,
        width_cm=decimal(req.width_cm) if req.width_cm else None,
        height_cm=decimal(req.height_cm) if req.height_cm else None,
    )
    return to_plain_dict(estimate)


@app.get("/logistics/methods")
async def logistics_methods():
    return list_methods()


class PipelineRequest(BaseModel):
    product: dict[str, Any]
    supplier_offer: dict[str, Any] | None = None
    market_listing: dict[str, Any] | None = None
    assumptions: dict[str, Any] | None = None


class WatchRequest(PipelineRequest):
    watch_rule: dict[str, Any] | None = None


@app.post("/pipeline/run")
async def pipeline_run(req: PipelineRequest) -> dict[str, Any]:
    try:
        raw = {
            **req.product,
            "supplier_offer": to_plain_dict(req.supplier_offer) if req.supplier_offer else {},
            "market_listing": to_plain_dict(req.market_listing) if req.market_listing else {},
            "assumptions": to_plain_dict(req.assumptions) if req.assumptions else {},
        }
        result = run_pipeline(raw)
        return result
    except (ValueError, KeyError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/pipeline/agents")
async def pipeline_agents():
    orch = PipelineOrchestrator()
    return orch.list_agents()


@app.post("/watch/evaluate")
async def watch_evaluate(req: WatchRequest) -> dict[str, Any]:
    raw = {
        **req.product,
        "supplier_offer": to_plain_dict(req.supplier_offer) if req.supplier_offer else {},
        "market_listing": to_plain_dict(req.market_listing) if req.market_listing else {},
        "assumptions": to_plain_dict(req.assumptions) if req.assumptions else {},
    }
    ctx = PipelineOrchestrator().run(raw)
    if not ctx.profit_analysis:
        raise HTTPException(status_code=400, detail={"message": "Pipeline failed", "logs": ctx.logs})

    rule_data = req.watch_rule or {}
    rule = build_watch_rule(
        product_id=rule_data.get("product_id"),
        title=rule_data.get("title") or ctx.profit_analysis.product.title,
        min_net_margin=rule_data.get("min_net_margin", ctx.profit_analysis.assumptions.min_net_margin),
        min_roi=rule_data.get("min_roi", ctx.profit_analysis.assumptions.min_roi),
        min_net_profit_usd=rule_data.get("min_net_profit_usd", 0),
        min_selling_price_usd=rule_data.get("min_selling_price_usd"),
        max_total_cost_usd=rule_data.get("max_total_cost_usd"),
        enabled=rule_data.get("enabled", True),
    )
    return to_plain_dict(evaluate_watch_rule(ctx.profit_analysis, rule))


def run_dev() -> None:
    import uvicorn
    uvicorn.run("cross_border_profit_agent.app:app", host="0.0.0.0", port=8000, reload=True)
