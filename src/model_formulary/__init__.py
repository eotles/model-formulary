"""model-formulary: a formulary of predictive ML models and clinical decision support tools.

Tools are defined as declarative JSON specs (see ``model_formulary/specs``) and
evaluated by a shared engine. The same specs power the Python API, the CLI, the
MCP server, and the static GitHub Pages site.

Quick start::

    from model_formulary import get_registry

    registry = get_registry()
    result = registry.run("cha2ds2_vasc", {
        "age": "65_74", "sex_female": True, "chf": False, "htn": True,
        "stroke_tia_te": False, "vascular_disease": False, "diabetes": True,
    })
    print(result.value, result.interpretation)
"""

from .engine import ToolResult, run_spec
from .registry import Registry, get_registry
from .tool import BaseTool, SpecTool

__version__ = "0.1.0"

__all__ = [
    "BaseTool",
    "Registry",
    "SpecTool",
    "ToolResult",
    "get_registry",
    "run_spec",
    "__version__",
]
