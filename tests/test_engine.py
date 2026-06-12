import math

import pytest

from model_formulary.engine import InputError, coerce_inputs, run_spec
from model_formulary.expressions import ExpressionError, evaluate

POINTS_SPEC = {
    "id": "demo_points",
    "name": "Demo",
    "type": "points",
    "inputs": [
        {"id": "flag", "label": "Flag", "type": "boolean", "points": 2},
        {
            "id": "level",
            "label": "Level",
            "type": "select",
            "options": [
                {"value": "lo", "label": "lo", "points": 0},
                {"value": "hi", "label": "hi", "points": 3},
            ],
        },
        {
            "id": "lab",
            "label": "Lab",
            "type": "number",
            "min": 0,
            "max": 100,
            "ranges": [
                {"max_lt": 10, "points": 0},
                {"max": 20, "points": 1},
                {"min_gt": 20, "points": 2},
            ],
        },
    ],
    "interpretation": [
        {"max": 2, "risk": "Low"},
        {"min": 3, "risk": "High", "text": "elevated"},
    ],
}


def test_points_scoring_and_interpretation():
    result = run_spec(POINTS_SPEC, {"flag": True, "level": "hi", "lab": 20})
    assert result.value == 6
    assert result.interpretation["risk"] == "High"
    assert result.detail["points"] == {"flag": 2, "level": 3, "lab": 1}


def test_range_boundaries():
    for lab, expected in [(9.99, 0), (10, 1), (20, 1), (20.01, 2)]:
        result = run_spec(POINTS_SPEC, {"flag": False, "level": "lo", "lab": lab})
        assert result.detail["points"]["lab"] == expected, lab


def test_boolean_coercion_accepts_strings_and_ints():
    spec_input = POINTS_SPEC["inputs"][0]
    values = coerce_inputs(
        POINTS_SPEC, {"flag": "true", "level": "lo", "lab": 1}
    )
    assert values["flag"] is True
    assert spec_input["type"] == "boolean"


def test_missing_unknown_and_out_of_range_inputs_raise():
    with pytest.raises(InputError, match="missing required input"):
        run_spec(POINTS_SPEC, {"flag": True, "level": "hi"})
    with pytest.raises(InputError, match="unknown inputs"):
        run_spec(POINTS_SPEC, {"flag": True, "level": "hi", "lab": 1, "bogus": 1})
    with pytest.raises(InputError, match="must be <= 100"):
        run_spec(POINTS_SPEC, {"flag": True, "level": "hi", "lab": 101})
    with pytest.raises(InputError, match="must be one of"):
        run_spec(POINTS_SPEC, {"flag": True, "level": "medium", "lab": 1})


def test_logistic_spec():
    spec = {
        "id": "demo_lr",
        "name": "Demo LR",
        "type": "logistic",
        "inputs": [
            {"id": "x", "label": "x", "type": "number"},
            {"id": "b", "label": "b", "type": "boolean"},
        ],
        "logistic": {"intercept": -1.0, "coefficients": {"x": 0.5, "b": 1.0}},
    }
    result = run_spec(spec, {"x": 2, "b": True})
    assert result.value == pytest.approx(1 / (1 + math.exp(-1.0)))
    assert result.unit == "probability"


def test_demo_status_adds_warning():
    spec = {
        "id": "d",
        "name": "d",
        "type": "logistic",
        "status": "demo",
        "inputs": [{"id": "x", "label": "x", "type": "number"}],
        "logistic": {"intercept": 0, "coefficients": {"x": 1}},
    }
    result = run_spec(spec, {"x": 0})
    assert any("DEMO MODEL" in w for w in result.warnings)


def test_stub_spec_raises_with_message():
    spec = {"id": "s", "name": "s", "type": "stub", "inputs": [], "stub_message": "licensed"}
    with pytest.raises(InputError, match="licensed"):
        run_spec(spec, {})


def test_expression_evaluator():
    assert evaluate("min(max(x, 1), 4)", {"x": 9}) == 4
    assert evaluate("where(a > 2, 10, 20)", {"a": 3}) == 10
    assert evaluate("ln(exp(1))", {}) == pytest.approx(1.0)
    assert evaluate("1 <= x <= 5", {"x": 3}) is True
    with pytest.raises(ExpressionError):
        evaluate("__import__('os')", {})
    with pytest.raises(ExpressionError):
        evaluate("x.real", {"x": 1})
    with pytest.raises(ExpressionError):
        evaluate("unknown_func(1)", {})
