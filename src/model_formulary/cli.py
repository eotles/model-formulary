"""Command-line interface.

Examples::

    model-formulary list
    model-formulary describe cha2ds2_vasc
    model-formulary run curb65 --set confusion=true --set bun_elevated=false \
        --set rr_ge30=true --set low_bp=false --set age_ge65=true
    model-formulary run meld_na --json '{"creatinine": 1.2, "bilirubin": 2.5, "inr": 1.4, "sodium": 131, "dialysis": false}'
    model-formulary mcp          # start the MCP server (stdio)
    model-formulary build-site   # regenerate docs/specs.json for GitHub Pages
"""

from __future__ import annotations

import argparse
import json
import sys

from .engine import InputError
from .registry import get_registry


def _parse_value(raw: str):
    lowered = raw.strip().lower()
    if lowered in ("true", "yes"):
        return True
    if lowered in ("false", "no"):
        return False
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw


def _collect_inputs(args) -> dict:
    inputs: dict = {}
    if args.json:
        inputs.update(json.loads(args.json))
    for item in args.set or []:
        if "=" not in item:
            raise SystemExit(f"--set expects key=value, got {item!r}")
        key, _, raw = item.partition("=")
        inputs[key.strip()] = _parse_value(raw)
    return inputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="model-formulary",
        description="A formulary of predictive ML models and clinical decision support tools.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List available tools")

    p_describe = sub.add_parser("describe", help="Show a tool's full spec")
    p_describe.add_argument("tool_id")

    p_run = sub.add_parser("run", help="Run a tool")
    p_run.add_argument("tool_id")
    p_run.add_argument("--json", help="Inputs as a JSON object")
    p_run.add_argument(
        "--set", action="append", metavar="KEY=VALUE", help="Set one input (repeatable)"
    )

    sub.add_parser("mcp", help="Start the MCP server over stdio")

    p_site = sub.add_parser(
        "build-site", help="Bundle all specs into docs/specs.json for the static site"
    )
    p_site.add_argument("--output", default="docs/specs.json")

    args = parser.parse_args(argv)
    registry = get_registry()

    if args.command == "list":
        for summary in registry.summaries():
            flag = "" if summary["status"] == "reference" else f" [{summary['status'].upper()}]"
            print(f"{summary['id']:<18} {summary['name']}{flag}")
        return 0

    if args.command == "describe":
        print(json.dumps(registry.get(args.tool_id).describe(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "run":
        try:
            result = registry.run(args.tool_id, _collect_inputs(args))
        except (InputError, KeyError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "mcp":
        from .mcp_server import serve

        serve()
        return 0

    if args.command == "build-site":
        specs = [tool.describe() for tool in registry.tools()]
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(specs, fh, indent=2, ensure_ascii=False)
        print(f"wrote {len(specs)} specs to {args.output}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
