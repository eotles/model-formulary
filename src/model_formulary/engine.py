"""Spec evaluation engine.

A tool spec is a plain dict (usually loaded from JSON) with one of three
scoring types:

- ``points``   — additive point score (most classic CDS calculators).
- ``formula``  — sequence of arithmetic steps (MELD-Na, Cockcroft-Gault, ...).
- ``logistic`` — logistic regression over the inputs (ML risk models).

See ``docs/SPEC_FORMAT.md`` for the full spec schema.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping

from .expressions import evaluate


class InputError(ValueError):
    """Raised when supplied inputs are missing or invalid."""


@dataclass
class ToolResult:
    tool_id: str
    tool_name: str
    value: float
    unit: str
    interpretation: dict | None
    detail: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    disclaimer: str | None = None

    def to_dict(self) -> dict:
        return {
            "tool_id": self.tool_id,
            "tool_name": self.tool_name,
            "value": self.value,
            "unit": self.unit,
            "interpretation": self.interpretation,
            "detail": self.detail,
            "warnings": self.warnings,
            "disclaimer": self.disclaimer,
        }


def _coerce_boolean(spec_input: dict, value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str) and value.strip().lower() in ("true", "false", "yes", "no", "1", "0"):
        return value.strip().lower() in ("true", "yes", "1")
    raise InputError(f"input '{spec_input['id']}' expects a boolean, got {value!r}")


def _coerce_number(spec_input: dict, value: Any) -> float:
    if isinstance(value, bool):
        raise InputError(f"input '{spec_input['id']}' expects a number, got {value!r}")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InputError(f"input '{spec_input['id']}' expects a number, got {value!r}") from None
    if not math.isfinite(number):
        raise InputError(f"input '{spec_input['id']}' must be finite")
    lo, hi = spec_input.get("min"), spec_input.get("max")
    if lo is not None and number < lo:
        raise InputError(f"input '{spec_input['id']}' must be >= {lo} (got {number})")
    if hi is not None and number > hi:
        raise InputError(f"input '{spec_input['id']}' must be <= {hi} (got {number})")
    return number


def _coerce_select(spec_input: dict, value: Any):
    values = [opt["value"] for opt in spec_input["options"]]
    if value in values:
        return value
    raise InputError(
        f"input '{spec_input['id']}' must be one of {values}, got {value!r}"
    )


def coerce_inputs(spec: dict, inputs: Mapping[str, Any]) -> dict:
    """Validate and normalize raw inputs against the spec's input definitions."""
    coerced: dict[str, Any] = {}
    known = {i["id"] for i in spec["inputs"]}
    unknown = set(inputs) - known
    if unknown:
        raise InputError(f"unknown inputs: {sorted(unknown)}")
    for spec_input in spec["inputs"]:
        input_id = spec_input["id"]
        if input_id not in inputs or inputs[input_id] is None:
            if "default" in spec_input:
                coerced[input_id] = spec_input["default"]
                continue
            raise InputError(f"missing required input: '{input_id}'")
        value = inputs[input_id]
        kind = spec_input["type"]
        if kind == "boolean":
            coerced[input_id] = _coerce_boolean(spec_input, value)
        elif kind == "number":
            coerced[input_id] = _coerce_number(spec_input, value)
        elif kind == "select":
            coerced[input_id] = _coerce_select(spec_input, value)
        else:
            raise InputError(f"input '{input_id}' has unsupported type '{kind}'")
    return coerced


def _range_points(spec_input: dict, value: float) -> float:
    """First-match range lookup.

    Each range supports: min (value >= min), min_gt (value > min_gt),
    max (value <= max), max_lt (value < max_lt). A range with no bounds
    is a catch-all.
    """
    for rng in spec_input["ranges"]:
        if "min" in rng and not value >= rng["min"]:
            continue
        if "min_gt" in rng and not value > rng["min_gt"]:
            continue
        if "max" in rng and not value <= rng["max"]:
            continue
        if "max_lt" in rng and not value < rng["max_lt"]:
            continue
        return rng["points"]
    raise InputError(
        f"value {value} for '{spec_input['id']}' did not match any scoring range"
    )


def _input_points(spec_input: dict, value: Any) -> float:
    kind = spec_input["type"]
    if kind == "boolean":
        return spec_input.get("points", 0) if value else spec_input.get("points_false", 0)
    if kind == "select":
        for opt in spec_input["options"]:
            if opt["value"] == value:
                return opt["points"]
        raise InputError(f"no option '{value}' for input '{spec_input['id']}'")
    if kind == "number":
        return _range_points(spec_input, value)
    raise InputError(f"unsupported input type '{kind}'")


def _interpret(spec: dict, value: float) -> dict | None:
    for band in spec.get("interpretation", []):
        if "min" in band and not value >= band["min"]:
            continue
        if "max" in band and not value <= band["max"]:
            continue
        return {k: band[k] for k in ("risk", "text") if k in band}
    return None


def _numeric_env(spec: dict, values: Mapping[str, Any]) -> dict:
    env = {}
    for spec_input in spec["inputs"]:
        value = values[spec_input["id"]]
        if spec_input["type"] == "select":
            # Selects expose their option's numeric "score" (defaults to points).
            for opt in spec_input["options"]:
                if opt["value"] == value:
                    value = opt.get("score", opt.get("points", 0))
                    break
        elif isinstance(value, bool):
            value = 1.0 if value else 0.0
        env[spec_input["id"]] = value
    return env


def run_spec(spec: dict, inputs: Mapping[str, Any]) -> ToolResult:
    """Run a tool spec against raw inputs and return a structured result."""
    if spec["type"] == "stub":
        raise InputError(
            spec.get(
                "stub_message",
                f"'{spec['id']}' is a catalog placeholder and cannot be run.",
            )
        )
    values = coerce_inputs(spec, inputs)
    warnings = list(spec.get("warnings", []))
    detail: dict[str, Any] = {}
    tool_type = spec["type"]

    if tool_type == "points":
        per_input = {i["id"]: _input_points(i, values[i["id"]]) for i in spec["inputs"]}
        value = sum(per_input.values())
        # Avoid float artifacts on half-point scores like Wells PE.
        value = round(value, 6)
        detail["points"] = per_input
        unit = spec.get("result", {}).get("unit", "points")
    elif tool_type == "formula":
        env = _numeric_env(spec, values)
        for step in spec["formula"]["steps"]:
            env[step["var"]] = evaluate(step["expr"], env)
        value = float(env[spec["formula"]["output"]])
        precision = spec["formula"].get("precision")
        if precision is not None:
            value = round(value, precision)
            if precision == 0:
                value = int(value)
        detail["steps"] = {s["var"]: env[s["var"]] for s in spec["formula"]["steps"]}
        unit = spec.get("result", {}).get("unit", "")
    elif tool_type == "logistic":
        env = _numeric_env(spec, values)
        model = spec["logistic"]
        linear = model["intercept"] + sum(
            coef * env[feature] for feature, coef in model["coefficients"].items()
        )
        value = 1.0 / (1.0 + math.exp(-linear))
        detail["linear_predictor"] = linear
        unit = "probability"
    else:
        raise InputError(f"unsupported tool type '{tool_type}'")

    if spec.get("status") == "demo":
        warnings.append(
            "DEMO MODEL: coefficients are illustrative placeholders, NOT the "
            "published/validated model. Do not use for clinical decisions."
        )

    return ToolResult(
        tool_id=spec["id"],
        tool_name=spec["name"],
        value=value,
        unit=unit,
        interpretation=_interpret(spec, value),
        detail=detail,
        warnings=warnings,
        disclaimer=spec.get("disclaimer"),
    )
