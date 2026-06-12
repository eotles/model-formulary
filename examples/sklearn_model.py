"""Example: hosting a trained scikit-learn model as a plugin.

Any Python model — a pickled sklearn pipeline, an ONNX session, XGBoost —
can be hosted by implementing ``BaseTool``. The registry treats it exactly
like the built-in spec tools: it appears in `model-formulary list`, the MCP
server, and the Python API.
"""

from typing import Any, Mapping

from model_formulary import BaseTool, ToolResult, get_registry


class SklearnRiskModel(BaseTool):
    """Wraps an estimator with a predict_proba method."""

    def __init__(self, tool_id: str, name: str, estimator, feature_names: list[str]):
        self.id = tool_id
        self.name = name
        self.estimator = estimator
        self.feature_names = feature_names

    def describe(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": "deterioration",
            "type": "python",
            "status": "local",
            "description": f"Locally hosted model over features: {', '.join(self.feature_names)}",
            "inputs": [
                {"id": f, "label": f, "type": "number"} for f in self.feature_names
            ],
            "disclaimer": "Locally trained model; validate before any clinical use.",
        }

    def run(self, inputs: Mapping[str, Any]) -> ToolResult:
        row = [[float(inputs[f]) for f in self.feature_names]]
        probability = float(self.estimator.predict_proba(row)[0][1])
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            value=probability,
            unit="probability",
            interpretation=None,
            disclaimer="Locally trained model; validate before any clinical use.",
        )


if __name__ == "__main__":
    # import joblib
    # estimator = joblib.load("my_model.pkl")
    # registry = get_registry()
    # registry.register(SklearnRiskModel("my_model", "My Risk Model", estimator,
    #                                    ["age", "heart_rate", "creatinine"]))
    print("see source for usage")
