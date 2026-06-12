"""Tool abstractions.

``SpecTool`` wraps a declarative JSON spec. ``BaseTool`` is the plugin
interface for hosting arbitrary Python models (pickled sklearn pipelines,
ONNX runtimes, vendor scoring APIs such as eCART) alongside spec tools.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping

from .engine import ToolResult, run_spec


class BaseTool(ABC):
    """Interface every hosted tool implements.

    Subclass this to host a real ML model. ``describe()`` must return enough
    metadata for clients (CLI, MCP, web) to render an input form; ``run()``
    must return a ``ToolResult``.
    """

    id: str
    name: str

    @abstractmethod
    def describe(self) -> dict:
        """Return tool metadata: id, name, description, inputs, citations."""

    @abstractmethod
    def run(self, inputs: Mapping[str, Any]) -> ToolResult:
        """Validate inputs and compute the tool's output."""


class SpecTool(BaseTool):
    """A tool backed by a declarative JSON spec."""

    def __init__(self, spec: dict):
        self.spec = spec
        self.id = spec["id"]
        self.name = spec["name"]

    def describe(self) -> dict:
        return self.spec

    def run(self, inputs: Mapping[str, Any]) -> ToolResult:
        return run_spec(self.spec, inputs)
