"""Command-line entrypoint for all phases."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from cross_border_profit_agent.agents import PipelineOrchestrator, _default_pipeline, run_pipeline
from cross_border_profit_agent.batch import batch_from_csv
from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.csv_import import supplier_offers_from_csv
from cross_border_profit_agent.duty import estimate_duty, list_hs_rules
from cross_border_profit_agent.export import export_batch_csv
from cross_border_profit_agent.io import build_analysis_inputs, load_json
from cross_border_profit_agent.logistics_templates import (
    estimate_logistics,
    list_methods,
)
from cross_border_profit_agent.models import Product, to_plain_dict
from cross_border_profit_agent.monitoring import (
    build_watch_rule,
    delete_watch_rule,
    evaluate_watch_rule,
    generate_watch_report,
    load_watch_rules,
    save_watch_rules,
    upsert_watch_rule,
)
from cross_border_profit_agent.rates import get_rate_cny_per_usd
from cross_border_profit_agent.report import render_markdown


def _cmd_analyze(args: argparse.Namespace) -> None:
    data = load_json(args.input)
    inputs = build_analysis_inputs(data)
    analysis = analyze_profit(**inputs)
    if args.format == "json":
        print(json.dumps(to_plain_dict(analysis), indent=2, ensure_ascii=False))
    else:
        print(render_markdown(analysis))


def _cmd_csv_import(args: argparse.Namespace) -> None:
    offers = supplier_offers_from_csv(args.input)
    print(json.dumps([to_plain_dict(o) for o in offers], indent=2, ensure_ascii=False))


def _cmd_batch(args: argparse.Namespace) -> None:
    result = batch_from_csv(
        args.input,
        default_selling_price_usd=args.price,
        default_freight_usd=args.freight,
        exchange_rate=args.rate,
        order_qty=args.quantity,
    )
    summary = result.summary
    print(f"Total: {summary.total}, Passed: {summary.passed}, Failed: {summary.failed}")
    print(f"Avg margin: {summary.avg_net_margin:.2%}, Avg ROI: {summary.avg_roi:.2%}")
    print()

    for r in summary.top_opportunities:
        print(f"  {r.product.title}: margin={r.net_margin:.2%}, ROI={r.roi:.2%}, "
              f"recommendation={r.risk.recommendation}")

    if args.export:
        out = export_batch_csv(result.rows, args.export)
        print(f"\nExported to: {out}")


def _cmd_rate(args: argparse.Namespace) -> None:
    rate = get_rate_cny_per_usd(force_refresh=args.refresh)
    print(json.dumps({
        "rate": float(rate.rate),
        "source": rate.source,
        "cached": rate.cached,
    }, indent=2))


def _cmd_logistics(args: argparse.Namespace) -> None:
    if args.list:
        methods = list_methods()
        print(json.dumps(methods, indent=2, ensure_ascii=False))
        return
    estimate = estimate_logistics(
        product_weight_g=args.weight,
        method=args.method,
        quantity=args.quantity,
        length_cm=args.length,
        width_cm=args.width,
        height_cm=args.height,
    )
    print(json.dumps(to_plain_dict(estimate), indent=2, ensure_ascii=False))


def _cmd_duty_lookup(args: argparse.Namespace) -> None:
    if args.list_rules:
        rules = list_hs_rules()
        print(json.dumps(rules, indent=2, ensure_ascii=False))
        return
    product = Product(
        title=args.title,
        category=args.category,
        material=args.material,
    )
    estimate = estimate_duty(product)
    print(json.dumps(to_plain_dict(estimate), indent=2, ensure_ascii=False))


def _cmd_pipeline(args: argparse.Namespace) -> None:
    if args.list_agents or not args.input:
        orch = PipelineOrchestrator()
        print(json.dumps(orch.list_agents(), indent=2, ensure_ascii=False))
        return

    data = load_json(args.input)
    csvs = [Path(p) for p in (args.csv or []) if Path(p).exists()] if args.csv else []
    result = run_pipeline(data, csv_paths=[str(p) for p in csvs])

    if args.format == "compact":
        d = result.get("decision") or {}
        print(f"Product: {d.get('product_title', 'N/A')}")
        if isinstance(d.get("net_margin"), (int, float)):
            print(f"Net margin: {d['net_margin']:.2%}")
        if isinstance(d.get("roi"), (int, float)):
            print(f"ROI: {d['roi']:.2%}")
        print(f"Risk: {d.get('risk_level', 'N/A')} ({d.get('risk_score', 'N/A')}/100)")
        rec = d.get("recommendation_label") or d.get("recommendation", "N/A")
        print(f"Recommendation: {rec}")
        match_score = d.get("match_score")
        print(f"Match: {d.get('match_level', 'N/A')} ({match_score})")
        print(f"\nPipeline Steps:")
        for log in result.get("logs", []):
            ok = "OK" if log.get("success", True) else "FAIL"
            print(f"  [{ok}] [{log.get('agent', '?')}] {log.get('message', '')}")
            for e in log.get("errors", []):
                print(f"       Error: {e}")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


def _cmd_watch(args: argparse.Namespace) -> None:
    data = load_json(args.input)
    csvs = [Path(p) for p in (args.csv or []) if Path(p).exists()] if args.csv else []
    ctx = PipelineOrchestrator().run(data, csv_paths=[str(p) for p in csvs])
    if not ctx.profit_analysis:
        print(json.dumps({"status": "failed", "logs": ctx.logs}, indent=2, ensure_ascii=False))
        return

    rule = build_watch_rule(
        product_id=args.product_id,
        title=args.title or ctx.profit_analysis.product.title,
        min_net_margin=args.min_margin,
        min_roi=args.min_roi,
        min_net_profit_usd=args.min_profit,
        min_selling_price_usd=args.min_price,
        max_total_cost_usd=args.max_cost,
    )
    evaluation = evaluate_watch_rule(ctx.profit_analysis, rule)

    if args.format == "compact":
        print(f"Status: {evaluation.status}")
        print(f"Product: {evaluation.snapshot.product_title}")
        print(f"Net margin: {evaluation.snapshot.net_margin:.2%}")
        print(f"ROI: {evaluation.snapshot.roi:.2%}")
        print(f"Net profit: ${evaluation.snapshot.net_profit_usd}")
        for alert in evaluation.alerts:
            print(f"[{alert.severity}] {alert.message}")
    else:
        print(json.dumps(to_plain_dict(evaluation), indent=2, ensure_ascii=False, default=str))


def _cmd_watch_rule(args: argparse.Namespace) -> None:
    if args.action == "list":
        rules = load_watch_rules(args.store)
        print(json.dumps([to_plain_dict(rule) for rule in rules], indent=2, ensure_ascii=False))
        return

    if args.action == "add":
        if not args.product_id and not args.title:
            raise SystemExit("watch-rule add requires --product-id or --title")
        rule = build_watch_rule(
            product_id=args.product_id,
            title=args.title,
            input_path=args.input,
            csv_paths=args.csv or [],
            min_net_margin=args.min_margin,
            min_roi=args.min_roi,
            min_net_profit_usd=args.min_profit,
            min_selling_price_usd=args.min_price,
            max_total_cost_usd=args.max_cost,
            enabled=not args.disabled,
        )
        rules = upsert_watch_rule(args.store, rule)
        print(json.dumps({
            "store": str(args.store),
            "count": len(rules),
            "rule": to_plain_dict(rule),
        }, indent=2, ensure_ascii=False))
        return

    if args.action == "remove":
        if not args.identifier:
            raise SystemExit("watch-rule remove requires --identifier")
        removed = delete_watch_rule(args.store, args.identifier)
        print(json.dumps({
            "store": str(args.store),
            "removed": removed,
            "count": len(load_watch_rules(args.store)),
        }, indent=2, ensure_ascii=False))
        return

    if args.action == "init":
        path = Path(args.store)
        rules = load_watch_rules(path) if path.exists() else []
        if not path.exists():
            save_watch_rules(path, rules)
        print(json.dumps({"store": str(path), "count": len(rules)}, indent=2, ensure_ascii=False))


def _cmd_watch_run(args: argparse.Namespace) -> None:
    rules = load_watch_rules(args.store)
    evaluations = []
    failures = []

    for rule in rules:
        if not rule.enabled:
            continue
        input_path = args.input or rule.input_path
        if not input_path:
            failures.append({
                "rule": to_plain_dict(rule),
                "error": "Missing input_path. Add --input or save rule with --input.",
            })
            continue

        try:
            data = load_json(input_path)
            csv_paths = args.csv or rule.csv_paths
            ctx = PipelineOrchestrator().run(data, csv_paths=csv_paths)
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as e:
            failures.append({"rule": to_plain_dict(rule), "input_path": input_path, "error": str(e)})
            continue

        if not ctx.profit_analysis:
            failures.append({"rule": to_plain_dict(rule), "input_path": input_path, "logs": ctx.logs})
            continue

        evaluations.append(evaluate_watch_rule(ctx.profit_analysis, rule))

    report = generate_watch_report(evaluations)
    report["summary"]["failed"] = len(failures)
    report["failures"] = failures

    if args.format == "compact":
        summary = report["summary"]
        print(f"Total rules evaluated: {summary['total']}")
        print(f"OK: {summary['ok']}, Alerting: {summary['alerting']}, Failed: {summary['failed']}")
        print(f"Critical alerts: {summary['critical_alerts']}")
        for item in report["alerts"]:
            title = item["snapshot"]["product_title"]
            print(f"\n{title}: {item['status']}")
            for alert in item["alerts"]:
                print(f"  [{alert['severity']}] {alert['message']}")
        for failure in failures:
            title = (failure.get("rule") or {}).get("title") or "unknown"
            print(f"\n{title}: failed")
            print(f"  {failure.get('error') or failure.get('logs')}")
    else:
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description="Cross-border product profit analysis toolkit.")
    sub = parser.add_subparsers(dest="command")

    p_analyze = sub.add_parser("analyze", help="Single product analysis from JSON")
    p_analyze.add_argument("input", help="Path to an analysis JSON file")
    p_analyze.add_argument("--format", choices=["json", "markdown"], default="markdown")

    p_csv = sub.add_parser("csv-import", help="Import supplier offers from CSV")
    p_csv.add_argument("input", help="Path to CSV file")

    p_batch = sub.add_parser("batch", help="Batch analysis from CSV")
    p_batch.add_argument("input", help="Path to CSV file with supplier offers")
    p_batch.add_argument("--price", type=float, default=12.99, help="Default selling price USD")
    p_batch.add_argument("--freight", type=float, default=1.50, help="Default freight USD/unit")
    p_batch.add_argument("--rate", type=float, default=7.20, help="Exchange rate CNY/USD")
    p_batch.add_argument("--quantity", type=int, default=100, help="Order quantity")
    p_batch.add_argument("--export", help="Export results to CSV file")

    p_rate = sub.add_parser("rate", help="Lookup current CNY/USD exchange rate")
    p_rate.add_argument("--refresh", action="store_true", help="Force refresh from API")

    p_logistics = sub.add_parser("logistics", help="Estimate logistics costs")
    p_logistics.add_argument("--list", action="store_true", dest="list", help="List available shipping methods")
    p_logistics.add_argument("--method", default="air", help="Shipping method (air/sea/express/sea_fast)")
    p_logistics.add_argument("--weight", type=float, help="Product weight in grams")
    p_logistics.add_argument("--quantity", type=int, default=1, help="Order quantity")
    p_logistics.add_argument("--length", type=float, help="Package length in cm")
    p_logistics.add_argument("--width", type=float, help="Package width in cm")
    p_logistics.add_argument("--height", type=float, help="Package height in cm")

    p_duty = sub.add_parser("duty", help="Lookup HS Code and estimate duty")
    p_duty.add_argument("--list-rules", action="store_true", help="List all HS Code rules")
    p_duty.add_argument("--title", default="", help="Product title")
    p_duty.add_argument("--category", default="unknown", help="Product category")
    p_duty.add_argument("--material", help="Product material")

    p_pipeline = sub.add_parser("pipeline", help="Run the full multi-agent analysis pipeline")
    p_pipeline.add_argument("input", nargs="?", help="Path to an input JSON file")
    p_pipeline.add_argument("--csv", action="append", help="Path to supplier CSV file (repeatable)")
    p_pipeline.add_argument("--format", choices=["json", "compact"], default="json", help="Output format")
    p_pipeline.add_argument("--list-agents", action="store_true", help="List available agents and exit")

    p_watch = sub.add_parser("watch", help="Evaluate a product analysis against monitoring thresholds")
    p_watch.add_argument("input", help="Path to a pipeline input JSON file")
    p_watch.add_argument("--csv", action="append", help="Path to supplier CSV file (repeatable)")
    p_watch.add_argument("--product-id", help="Optional product/watch identifier")
    p_watch.add_argument("--title", help="Optional watch title")
    p_watch.add_argument("--min-margin", type=float, default=0.25, help="Minimum net margin")
    p_watch.add_argument("--min-roi", type=float, default=0.50, help="Minimum ROI")
    p_watch.add_argument("--min-profit", type=float, default=0.0, help="Minimum net profit USD")
    p_watch.add_argument("--min-price", type=float, help="Minimum selling price USD")
    p_watch.add_argument("--max-cost", type=float, help="Maximum total cost USD")
    p_watch.add_argument("--format", choices=["json", "compact"], default="json", help="Output format")

    p_watch_rule = sub.add_parser("watch-rule", help="Manage local JSON watch rules")
    p_watch_rule.add_argument("action", choices=["list", "add", "remove", "init"], help="Rule action")
    p_watch_rule.add_argument("--store", default="data/watch_rules.json", help="JSON watch rule store")
    p_watch_rule.add_argument("--identifier", help="Product ID or title for remove")
    p_watch_rule.add_argument("--product-id", help="Optional product/watch identifier")
    p_watch_rule.add_argument("--title", help="Watch title")
    p_watch_rule.add_argument("--input", help="Pipeline input JSON path for watch-run")
    p_watch_rule.add_argument("--csv", action="append", help="Supplier CSV path for watch-run")
    p_watch_rule.add_argument("--min-margin", type=float, default=0.25, help="Minimum net margin")
    p_watch_rule.add_argument("--min-roi", type=float, default=0.50, help="Minimum ROI")
    p_watch_rule.add_argument("--min-profit", type=float, default=0.0, help="Minimum net profit USD")
    p_watch_rule.add_argument("--min-price", type=float, help="Minimum selling price USD")
    p_watch_rule.add_argument("--max-cost", type=float, help="Maximum total cost USD")
    p_watch_rule.add_argument("--disabled", action="store_true", help="Create the rule disabled")

    p_watch_run = sub.add_parser("watch-run", help="Run all saved watch rules and print a report")
    p_watch_run.add_argument("--store", default="data/watch_rules.json", help="JSON watch rule store")
    p_watch_run.add_argument("--input", help="Override input JSON path for all rules")
    p_watch_run.add_argument("--csv", action="append", help="Override supplier CSV path for all rules")
    p_watch_run.add_argument("--format", choices=["json", "compact"], default="json", help="Output format")

    args = parser.parse_args()
    if args.command == "analyze" or args.command is None:
        _cmd_analyze(args)
    elif args.command == "csv-import":
        _cmd_csv_import(args)
    elif args.command == "batch":
        _cmd_batch(args)
    elif args.command == "rate":
        _cmd_rate(args)
    elif args.command == "logistics":
        _cmd_logistics(args)
    elif args.command == "duty":
        _cmd_duty_lookup(args)
    elif args.command == "pipeline":
        _cmd_pipeline(args)
    elif args.command == "watch":
        _cmd_watch(args)
    elif args.command == "watch-rule":
        _cmd_watch_rule(args)
    elif args.command == "watch-run":
        _cmd_watch_run(args)


if __name__ == "__main__":
    main()
