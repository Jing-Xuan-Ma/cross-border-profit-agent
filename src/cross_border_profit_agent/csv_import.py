"""CSV supplier quote import with bilingual column support."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cross_border_profit_agent.money import decimal
from cross_border_profit_agent.models import SupplierOffer


COLUMN_ALIASES: dict[str, str] = {
    "title": {"title", "商品标题", "商品名称", "产品名称", "name", "product"},
    "unit_price_cny": {"unit_price_cny", "单价", "采购价", "价格", "price", "unit price"},
    "moq": {"moq", "起订量", "最小起订量", "min order qty"},
    "domestic_shipping_cny": {"domestic_shipping_cny", "国内运费", "运费", "shipping"},
    "packaging_cny_per_unit": {"packaging_cny_per_unit", "包装费", "packaging"},
    "inspection_cny_per_unit": {"inspection_cny_per_unit", "质检费", "inspection"},
    "supplier_score": {"supplier_score", "供应商评分", "评分", "score", "rating"},
    "url": {"url", "链接", "商品链接", "link", "source"},
    "category": {"category", "类目", "品类", "分类"},
    "material": {"material", "材质", "材料"},
    "weight_g": {"weight_g", "重量(g)", "重量", "weight", "weight_g"},
    "length_cm": {"length_cm", "长(cm)", "长度", "length", "length_cm"},
    "width_cm": {"width_cm", "宽(cm)", "宽度", "width", "width_cm"},
    "height_cm": {"height_cm", "高(cm)", "高度", "height", "height_cm"},
    "pack_quantity": {"pack_quantity", "包装数量", "数量", "pack qty"},
    "source": {"source", "来源", "货源", "platform"},
}


def normalize_header(header: str) -> str:
    header = header.strip().lower().replace("-", "_").replace(" ", "_")
    for canonical, aliases in COLUMN_ALIASES.items():
        if header in aliases:
            return canonical
    return header


def parse_csv(filepath: str | Path, source: str = "csv") -> list[dict[str, Any]]:
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {filepath}")

    with path.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no headers")

        headers = [normalize_header(h) for h in reader.fieldnames]
        rows: list[dict[str, Any]] = []
        for row_num, raw in enumerate(reader, start=2):
            normalized = {headers[i]: raw.get(h, "") for i, h in enumerate(reader.fieldnames)}
            title = (normalized.get("title") or "").strip()
            price_raw = (normalized.get("unit_price_cny") or "").strip()
            if not title and not price_raw:
                continue
            if not title:
                raise ValueError(f"Row {row_num}: missing title")
            if not price_raw:
                raise ValueError(f"Row {row_num}: missing unit_price_cny")
            row = {"title": title, "unit_price_cny": price_raw, "source": source}
            for field in (
                "moq", "domestic_shipping_cny", "packaging_cny_per_unit",
                "inspection_cny_per_unit", "supplier_score", "url",
                "category", "material", "weight_g", "length_cm", "width_cm",
                "height_cm", "pack_quantity",
            ):
                val = (normalized.get(field) or "").strip()
                if val:
                    row[field] = val
            rows.append(row)
    return rows


def supplier_offers_from_csv(
    filepath: str | Path, source: str = "csv"
) -> list[SupplierOffer]:
    rows = parse_csv(filepath, source=source)
    offers: list[SupplierOffer] = []
    for row in rows:
        offer = SupplierOffer(
            source=source,
            unit_price_cny=decimal(row["unit_price_cny"]),
            moq=int(decimal(row.get("moq", 1))),
            domestic_shipping_cny=decimal(row.get("domestic_shipping_cny", 0)),
            packaging_cny_per_unit=decimal(row.get("packaging_cny_per_unit", 0)),
            inspection_cny_per_unit=decimal(row.get("inspection_cny_per_unit", 0)),
            supplier_score=(
                decimal(row["supplier_score"]) if row.get("supplier_score") else None
            ),
            url=row.get("url"),
        )
        offers.append(offer)
    return offers