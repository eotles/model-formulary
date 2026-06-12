"""Example: hosting a licensed/proprietary model (eCART) as a plugin.

eCART's weights are licensed by AgileMD and cannot ship with model-formulary,
so the built-in ``ecart`` entry is a catalog stub. If your institution licenses
eCART (or any other vendor model), wrap your scoring endpoint in a ``BaseTool``
and register it alongside the built-in tools:

    python examples/ecart_plugin.py
"""

from model_formulary import BaseTool, ToolResult, get_registry


class LicensedECart(BaseTool):
    id = "ecart_licensed"
    name = "eCART (licensed endpoint)"

    def __init__(self, endpoint: str, api_key: str):
        self.endpoint = endpoint
        self.api_key = api_key

    def describe(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": "deterioration",
            "type": "python",
            "status": "licensed",
            "description": "Scores deterioration risk via your licensed eCART endpoint.",
            "inputs": [
                {"id": "patient_id", "label": "Patient identifier", "type": "string"},
            ],
        }

    def run(self, inputs) -> ToolResult:
        # Replace with a real call to your licensed scoring service, e.g.:
        #   response = requests.post(self.endpoint, json=inputs,
        #                            headers={"Authorization": f"Bearer {self.api_key}"})
        #   score = response.json()["score"]
        raise NotImplementedError("wire this up to your licensed eCART endpoint")


if __name__ == "__main__":
    registry = get_registry()
    registry.register(LicensedECart("https://example.org/ecart", api_key="..."))
    print("registered tools:", ", ".join(registry.ids()))
