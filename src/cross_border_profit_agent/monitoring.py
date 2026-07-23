"""Phase 4 monitoring primitives for margin and opportunity watches."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cross_border_profit_agent.models import ProfitAnalysis, to_plain_dict


@dataclass(slots=True)
class WatchRule:
    product_id: str | None = None
    title: str | None = None
    input_path: str | None = None
    csv_paths: list[str] = field(default_factory=list)
    min_net_margin: Decimal = Decimal("0.25")
    min_roi: Decimal = Decimal("0.50")
    min_net_profit_usd: Decimal = Decimal("0")
    min_selling_price_usd: Decimal | None = None
    max_total_cost_usd: Decimal | None = None
    enabled: bool = True


@dataclass(slots=True)
class WatchSnapshot:
    product_title: str
    selling_price_usd: Decimal
    total_cost_usd: Decimal
    net_profit_usd: Decimal
    net_margin: Decimal
    roi: Decimal
    risk_level: str
    recommendation: str


@dataclass(slots=True)
class WatchAlert:
    metric: str
    severity: str
    message: str
    current: Decimal
    threshold: Decimal


@dataclass(slots=True)
class WatchEvaluation:
    status: str
    rule: WatchRule
    snapshot: WatchSnapshot
    alerts: list[WatchAlert] = field(default_factory=list)
    manual_checks: list[str] = field(default_factory=list)


def build_watch_rule(
    *,
    product_id: str | None = None,
    title: str | None = None,
    input_path: str | None = None,
    csv_paths: list[str] | None = None,
    min_net_margin: Decimal = Decimal("0.25"),
    min_roi: Decimal = Decimal("0.50"),
    min_net_profit_usd: Decimal = Decimal("0"),
    min_selling_price_usd: Decimal | None = None,
    max_total_cost_usd: Decimal | None = None,
    enabled: bool = True,
) -> WatchRule:
    return WatchRule(
        product_id=product_id,
        title=title,
        input_path=input_path,
        csv_paths=list(csv_paths or []),
        min_net_margin=Decimal(str(min_net_margin)),
        min_roi=Decimal(str(min_roi)),
        min_net_profit_usd=Decimal(str(min_net_profit_usd)),
        min_selling_price_usd=_optional_decimal(min_selling_price_usd),
        max_total_cost_usd=_optional_decimal(max_total_cost_usd),
        enabled=enabled,
    )


def snapshot_from_analysis(analysis: ProfitAnalysis) -> WatchSnapshot:
    return WatchSnapshot(
        product_title=analysis.product.title,
        selling_price_usd=analysis.market_listing.selling_price_usd,
        total_cost_usd=analysis.cost_breakdown.total_cost_usd,
        net_profit_usd=analysis.net_profit_usd,
        net_margin=analysis.net_margin,
        roi=analysis.roi,
        risk_level=analysis.risk.level,
        recommendation=analysis.risk.recommendation,
    )


def evaluate_watch_rule(
    analysis: ProfitAnalysis,
    rule: WatchRule | None = None,
) -> WatchEvaluation:
    rule = rule or WatchRule(
        title=analysis.product.title,
        min_net_margin=analysis.assumptions.min_net_margin,
        min_roi=analysis.assumptions.min_roi,
    )
    snapshot = snapshot_from_analysis(analysis)

    if not rule.enabled:
        return WatchEvaluation(
            status="disabled",
            rule=rule,
            snapshot=snapshot,
            manual_checks=analysis.risk.manual_checks,
        )

    alerts: list[WatchAlert] = []
    _add_below_alert(
        alerts,
        metric="net_margin",
        label="Net margin",
        current=snapshot.net_margin,
        threshold=rule.min_net_margin,
        severity="critical",
    )
    _add_below_alert(
        alerts,
        metric="roi",
        label="ROI",
        current=snapshot.roi,
        threshold=rule.min_roi,
        severity="critical",
    )
    _add_below_alert(
        alerts,
        metric="net_profit_usd",
        label="Net profit",
        current=snapshot.net_profit_usd,
        threshold=rule.min_net_profit_usd,
        severity="warning",
    )
    if rule.min_selling_price_usd is not None:
        _add_below_alert(
            alerts,
            metric="selling_price_usd",
            label="Selling price",
            current=snapshot.selling_price_usd,
            threshold=rule.min_selling_price_usd,
            severity="warning",
        )
    if rule.max_total_cost_usd is not None and snapshot.total_cost_usd > rule.max_total_cost_usd:
        alerts.append(WatchAlert(
            metric="total_cost_usd",
            severity="warning",
            message=f"Total cost {snapshot.total_cost_usd} is above threshold {rule.max_total_cost_usd}",
            current=snapshot.total_cost_usd,
            threshold=rule.max_total_cost_usd,
        ))

    status = "alert" if alerts else "ok"
    return WatchEvaluation(
        status=status,
        rule=rule,
        snapshot=snapshot,
        alerts=alerts,
        manual_checks=analysis.risk.manual_checks,
    )


def generate_watch_report(evaluations: list[WatchEvaluation]) -> dict[str, object]:
    active = [e for e in evaluations if e.status != "disabled"]
    alerting = [e for e in active if e.alerts]
    critical_alerts = [alert for e in active for alert in e.alerts if alert.severity == "critical"]
    opportunities = [e for e in active if not e.alerts]

    return {
        "summary": {
            "total": len(evaluations),
            "active": len(active),
            "ok": len(opportunities),
            "alerting": len(alerting),
            "critical_alerts": len(critical_alerts),
        },
        "alerts": [to_plain_dict(e) for e in alerting],
        "opportunities": [to_plain_dict(e) for e in opportunities],
    }


def watch_rule_from_dict(data: dict[str, Any]) -> WatchRule:
    return build_watch_rule(
        product_id=data.get("product_id"),
        title=data.get("title"),
        input_path=data.get("input_path"),
        csv_paths=data.get("csv_paths") or [],
        min_net_margin=data.get("min_net_margin", Decimal("0.25")),
        min_roi=data.get("min_roi", Decimal("0.50")),
        min_net_profit_usd=data.get("min_net_profit_usd", Decimal("0")),
        min_selling_price_usd=data.get("min_selling_price_usd"),
        max_total_cost_usd=data.get("max_total_cost_usd"),
        enabled=bool(data.get("enabled", True)),
    )


def load_watch_rules(path: str | Path) -> list[WatchRule]:
    store_path = Path(path)
    if not store_path.exists():
        return []

    with store_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict):
        rows = data.get("rules", [])
    elif isinstance(data, list):
        rows = data
    else:
        raise ValueError("watch rule store must contain a JSON object or array")

    if not isinstance(rows, list):
        raise ValueError("watch rule store 'rules' must be a list")
    return [watch_rule_from_dict(row) for row in rows if isinstance(row, dict)]


def save_watch_rules(path: str | Path, rules: list[WatchRule]) -> Path:
    store_path = Path(path)
    store_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"rules": [to_plain_dict(rule) for rule in rules]}
    with store_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return store_path


def upsert_watch_rule(path: str | Path, rule: WatchRule) -> list[WatchRule]:
    rules = load_watch_rules(path)
    key = _rule_key(rule)
    replaced = False
    updated: list[WatchRule] = []
    for existing in rules:
        if _rule_key(existing) == key:
            updated.append(rule)
            replaced = True
        else:
            updated.append(existing)
    if not replaced:
        updated.append(rule)
    save_watch_rules(path, updated)
    return updated


def delete_watch_rule(path: str | Path, identifier: str) -> bool:
    rules = load_watch_rules(path)
    remaining = [rule for rule in rules if identifier not in {rule.product_id, rule.title}]
    if len(remaining) == len(rules):
        return False
    save_watch_rules(path, remaining)
    return True


def _add_below_alert(
    alerts: list[WatchAlert],
    *,
    metric: str,
    label: str,
    current: Decimal,
    threshold: Decimal,
    severity: str,
) -> None:
    if current < threshold:
        alerts.append(WatchAlert(
            metric=metric,
            severity=severity,
            message=f"{label} {current} is below threshold {threshold}",
            current=current,
            threshold=threshold,
        ))


def _optional_decimal(value: Decimal | int | float | str | None) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def _rule_key(rule: WatchRule) -> str:
    if rule.product_id:
        return f"id:{rule.product_id}"
    if rule.title:
        return f"title:{rule.title}"
    raise ValueError("watch rule requires product_id or title")
