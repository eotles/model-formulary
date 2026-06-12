# Model Formulary

A formulary of predictive ML models and clinical decision support (CDS) tools that can be run:

- **programmatically** (Python API),
- from the **command line**,
- as an **MCP server** (so LLM agents can call the calculators), and
- in the browser via an MDCalc-style **GitHub Pages site**.

> ⚠️ **For research and education only.** Nothing here is a medical device, and no output is a substitute for clinical judgment.

## How it works

Every tool is a declarative **JSON spec** (`src/model_formulary/specs/`) describing its inputs, scoring logic (additive points, formula steps, or logistic regression), interpretation bands, and citation. Two thin engines evaluate the same specs:

- `model_formulary/engine.py` — powers the Python API, CLI, and MCP server.
- `docs/engine.js` — powers the static site.

CI runs golden-value tests against the Python engine and a parity check against the JS engine, so the website always computes exactly what the package does.

## Installation

```bash
pip install -e .          # core (stdlib only)
pip install -e .[mcp]     # + MCP server support
pip install -e .[dev]     # + pytest
```

## Usage

### Python

```python
from model_formulary import get_registry

registry = get_registry()
result = registry.run("cha2ds2_vasc", {
    "age": "65_74", "sex_female": True, "chf": False, "htn": True,
    "stroke_tia_te": False, "vascular_disease": False, "diabetes": True,
})
print(result.value)                 # 4
print(result.interpretation)        # {'risk': 'Moderate–high', 'text': ...}
```

### CLI

```bash
model-formulary list
model-formulary describe meld_na
model-formulary run meld_na --json '{"creatinine": 1.2, "bilirubin": 2.5, "inr": 1.4, "sodium": 131, "dialysis": false}'
model-formulary run curb65 --set confusion=true --set bun_elevated=false \
    --set rr_ge30=true --set low_bp=false --set age_ge65=true
```

### MCP server

```bash
model-formulary mcp   # stdio transport
```

Client configuration:

```json
{
  "mcpServers": {
    "model-formulary": { "command": "model-formulary", "args": ["mcp"] }
  }
}
```

Exposes `list_formulary_tools`, `describe_formulary_tool`, and `run_formulary_tool`.

### Website (GitHub Pages)

`docs/` is a static MDCalc-style site: searchable index, per-tool forms, live results with risk bands and citations. `.github/workflows/pages.yml` deploys it on every push to `main` (enable **Settings → Pages → Source: GitHub Actions**). Preview locally:

```bash
model-formulary build-site          # bundle specs into docs/specs.json
python -m http.server -d docs 8000  # http://localhost:8000
```

## What's in the formulary

**Classic CDS calculators** (validated published logic, golden-value tested): CHA₂DS₂-VASc, HAS-BLED, HEART, TIMI (UA/NSTEMI), Wells' DVT, Wells' PE, PERC, CURB-65, qSOFA, SOFA, SIRS, NEWS2, LRINEC, Centor (McIsaac), Glasgow Coma Scale, Child-Pugh, MELD-Na, Cockcroft-Gault, FIB-4, APGAR.

**ML risk models:**

| Tool | Status | Notes |
| --- | --- | --- |
| MCURES (in-hospital deterioration) | `demo` | Model *structure* with placeholder coefficients. The published, validated weights are not redistributed here — load yours via `MODEL_FORMULARY_PATH` or a plugin. |
| Michigan CDI (C. difficile risk) | `demo` | Same: facility-specific models must be trained/validated locally. |
| eCART | `proprietary` stub | Weights are licensed (AgileMD) and cannot ship. See `examples/ecart_plugin.py` for wrapping a licensed endpoint. |

Tools with status `demo` emit a prominent warning in every result and on the website. **Never use demo outputs for clinical decisions.**

## Hosting your own models

1. **Spec files** — drop JSON specs in a directory and set `MODEL_FORMULARY_PATH=/path/to/specs`. Supports `points`, `formula`, and `logistic` types (see `docs/SPEC_FORMAT.md`). This is how you load real logistic-model coefficients (e.g., validated MCURES weights) without committing them.
2. **Python plugins** — subclass `model_formulary.BaseTool` for anything else (sklearn pipelines, ONNX, vendor APIs). See `examples/`.

## Development

```bash
pip install -e .[dev]
python -m pytest -q              # golden-value + engine tests
node scripts/parity_check.js     # JS/Python engine parity
model-formulary build-site       # refresh docs/specs.json after editing specs
```

## License

MIT
