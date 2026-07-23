"""Command-line entrypoint for Phase 1 manual analysis."""

from __future__ import annotations

import argparse
import json

from cross_border_profit_agent.calculator import analyze_profit
from cross_border_profit_agent.io import build_analysis_inputs, load_json
from cross_border_profit_agent.models import to_plain_dict
from cross_border_profit_agent.report import render_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze cross-border product profitability.")
    parser.add_argument("input", help="Path to an analysis JSON file.")
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="markdown",
        help="Output format. Defaults to markdown.",
    )
    args = parser.parse_args()

    data = load_json(args.input)
    inputs = build_analysis_inputs(data)
    analysis = analyze_profit(**inputs)

    if args.format == "json":
        print(json.dumps(to_plain_dict(analysis), indent=2, ensure_ascii=False))
    else:
        print(render_markdown(analysis))


if __name__ == "__main__":
    main()
