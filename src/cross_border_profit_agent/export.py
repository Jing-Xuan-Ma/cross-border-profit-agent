"""Export analysis results to CSV."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from cross_border_profit_agent.models import ProfitAnalysis, to_plain_dict


EXPORT_FIELDS = [
    ("product.title", "商品标题"),
    ("supplier_offer.source", "货源"),
    ("supplier_offer.unit_price_cny", "采购价(CNY)"),
    ("market_listing.platform", "平台"),
    ("market_listing.selling_price_usd", "售价(USD)"),
    ("cost_breakdown.total_cost_usd", "总成本(USD)"),
    ("net_profit_usd", "净利润(USD)"),
    ("net_margin", "净利润率"),
    ("roi", "ROI"),
    ("risk.level", "风险等级"),
    ("risk.score", "风险评分"),
    ("risk.recommendation", "建议"),
]


def _get_nested(d: dict[str, Any], path: str) -> Any:
    keys = path.split(".")
    for key in keys:
        if isinstance(d, dict):
            d = d.get(key, "")
        else:
            return ""
    return d


def export_to_csv(
    analyses: list[ProfitAnalysis],
    output_path: str | Path,
) -> str:
    path = Path(output_path)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([label for _, label in EXPORT_FIELDS])
        for analysis in analyses:
            flat = to_plain_dict(analysis)
            row = [_get_nested(flat, field) for field, _ in EXPORT_FIELDS]
            writer.writerow(row)
    return str(path)


def export_batch_csv(
    analyses: list[ProfitAnalysis],
    output_path: str | Path = "analysis_results.csv",
) -> str:
    return export_to_csv(analyses, output_path)