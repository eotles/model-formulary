# Tool spec format

Every tool is a JSON object evaluated identically by `model_formulary/engine.py` (Python) and `docs/engine.js` (browser).

## Common fields

```jsonc
{
  "id": "curb65",                  // unique, snake_case
  "name": "CURB-65 Score",
  "version": "1.0.0",
  "category": "pulmonology",       // grouping for the website
  "type": "points",                // points | formula | logistic | stub
  "status": "reference",           // reference | demo | proprietary
  "description": "...",
  "citation": "...",
  "inputs": [ ... ],
  "result": { "unit": "points", "min": 0, "max": 5 },
  "interpretation": [              // ordered, first match wins
    { "max": 1, "risk": "Low", "text": "..." },
    { "min": 2, "max": 2, "risk": "Moderate", "text": "..." },
    { "min": 3, "risk": "High", "text": "..." }
  ],
  "disclaimer": "..."
}
```

`status: "demo"` causes the engine to append a prominent "DEMO MODEL" warning to every result; use it for any spec whose coefficients are placeholders.

## Inputs

```jsonc
{ "id": "age_ge65", "label": "Age ≥65", "type": "boolean", "points": 1 }
// optional: "points_false" for points awarded when false

{ "id": "age", "label": "Age", "type": "select",
  "options": [
    { "value": "lt65", "label": "<65", "points": 0 },
    { "value": "ge75", "label": "≥75", "points": 2, "score": 80 }
    // "score" (fallback: "points") is the numeric value used by
    // formula/logistic tools; selects in points tools just use "points".
  ] }

{ "id": "wbc", "label": "WBC", "type": "number", "unit": "×10³/µL",
  "min": 0, "max": 500,            // validation bounds
  "ranges": [                       // ordered, first match wins (points tools)
    { "max_lt": 15, "points": 0 },  // value < 15
    { "max": 25, "points": 1 },     // value <= 25
    { "min_gt": 25, "points": 2 }   // value > 25  ("min" = value >= min)
  ] }
```

## Scoring types

**points** — sum of per-input points (booleans, select options, number ranges).

**formula** — ordered assignment steps over a whitelisted expression grammar
(`+ - * / % **`, comparisons, `ln log10 exp sqrt abs min max floor ceil round
where`). Booleans become 0/1; selects contribute their `score`. Avoid chained
comparisons (`a < b < c`) — they differ between Python and JavaScript.

```jsonc
"formula": {
  "steps": [
    { "var": "cr", "expr": "min(max(where(dialysis, 4, creatinine), 1), 4)" },
    { "var": "score", "expr": "round(10 * (0.957 * ln(cr) + 0.643))" }
  ],
  "output": "score",
  "precision": 0
}
```

**logistic** — `P = sigmoid(intercept + Σ coef·x)` over numeric/boolean inputs:

```jsonc
"logistic": { "intercept": -5.0, "coefficients": { "age": 0.02, "ppi_use": 0.4 } }
```

**stub** — catalog placeholder that cannot run (e.g., proprietary models);
provide a `stub_message`.

## Distributing specs

Built-in specs live in `src/model_formulary/specs/`. Additional spec
directories are loaded from the `MODEL_FORMULARY_PATH` environment variable
(`os.pathsep`-separated) — use this to load validated model weights you
cannot commit. After changing built-in specs, run `model-formulary build-site`
to refresh `docs/specs.json` (CI enforces sync).
