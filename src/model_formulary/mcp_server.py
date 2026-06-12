"""MCP server exposing the formulary.

Run with ``model-formulary mcp`` (stdio transport), or point an MCP client at:

    {
      "mcpServers": {
        "model-formulary": {
          "command": "model-formulary",
          "args": ["mcp"]
        }
      }
    }

Requires the ``mcp`` extra: ``pip install model-formulary[mcp]``.
"""

from __future__ import annotations

from typing import Any

from .engine import InputError
from .registry import get_registry


def build_server():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise SystemExit(
            "The MCP server requires the 'mcp' package: pip install model-formulary[mcp]"
        ) from exc

    registry = get_registry()
    server = FastMCP(
        "model-formulary",
        instructions=(
            "A formulary of clinical decision support calculators and risk models. "
            "Call list_formulary_tools to browse, describe_formulary_tool for input "
            "schemas, and run_formulary_tool to compute a score. All outputs are for "
            "research/education and are not a substitute for clinical judgment. Tools "
            "with status 'demo' use placeholder coefficients and must never inform "
            "real clinical decisions."
        ),
    )

    @server.tool()
    def list_formulary_tools() -> list[dict]:
        """List all hosted tools with id, name, category, type, and status."""
        return registry.summaries()

    @server.tool()
    def describe_formulary_tool(tool_id: str) -> dict:
        """Get a tool's full spec: inputs (ids, types, units, options), scoring, interpretation bands, and citation."""
        try:
            return registry.get(tool_id).describe()
        except KeyError as exc:
            return {"error": str(exc)}

    @server.tool()
    def run_formulary_tool(tool_id: str, inputs: dict[str, Any]) -> dict:
        """Run a tool. `inputs` maps input ids (from describe_formulary_tool) to values: booleans, numbers, or select option values."""
        try:
            return registry.run(tool_id, inputs).to_dict()
        except (InputError, KeyError) as exc:
            return {"error": str(exc)}

    return server


def serve() -> None:
    build_server().run()


if __name__ == "__main__":
    serve()
