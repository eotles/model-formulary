"""Tool registry.

Loads the built-in JSON specs shipped with the package, plus any extra spec
directories listed in the ``MODEL_FORMULARY_PATH`` environment variable
(os.pathsep-separated). Python model plugins are added with
``Registry.register``.
"""

from __future__ import annotations

import json
import os
from importlib import resources
from pathlib import Path
from typing import Any, Iterable, Mapping

from .engine import ToolResult
from .tool import BaseTool, SpecTool


class Registry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    # -- registration -------------------------------------------------------

    def register(self, tool: BaseTool) -> None:
        if tool.id in self._tools:
            raise ValueError(f"tool '{tool.id}' is already registered")
        self._tools[tool.id] = tool

    def register_spec(self, spec: dict) -> None:
        self.register(SpecTool(spec))

    def load_spec_file(self, path: str | Path) -> None:
        with open(path, encoding="utf-8") as fh:
            self.register_spec(json.load(fh))

    def load_spec_dir(self, directory: str | Path) -> None:
        for path in sorted(Path(directory).glob("*.json")):
            self.load_spec_file(path)

    # -- lookup / execution --------------------------------------------------

    def __contains__(self, tool_id: str) -> bool:
        return tool_id in self._tools

    def ids(self) -> list[str]:
        return sorted(self._tools)

    def tools(self) -> Iterable[BaseTool]:
        return [self._tools[tool_id] for tool_id in self.ids()]

    def get(self, tool_id: str) -> BaseTool:
        try:
            return self._tools[tool_id]
        except KeyError:
            raise KeyError(
                f"unknown tool '{tool_id}'; available: {', '.join(self.ids())}"
            ) from None

    def summaries(self) -> list[dict]:
        out = []
        for tool in self.tools():
            spec = tool.describe()
            out.append(
                {
                    "id": tool.id,
                    "name": tool.name,
                    "category": spec.get("category", "other"),
                    "type": spec.get("type", "python"),
                    "status": spec.get("status", "reference"),
                    "description": spec.get("description", ""),
                }
            )
        return out

    def run(self, tool_id: str, inputs: Mapping[str, Any]) -> ToolResult:
        return self.get(tool_id).run(inputs)


def get_registry(include_env_path: bool = True) -> Registry:
    """Build a registry with all built-in specs (and MODEL_FORMULARY_PATH extras)."""
    registry = Registry()
    spec_root = resources.files("model_formulary") / "specs"
    for entry in sorted(spec_root.iterdir(), key=lambda e: e.name):
        if entry.name.endswith(".json"):
            registry.register_spec(json.loads(entry.read_text(encoding="utf-8")))
    if include_env_path:
        for directory in os.environ.get("MODEL_FORMULARY_PATH", "").split(os.pathsep):
            if directory.strip():
                registry.load_spec_dir(directory.strip())
    return registry
