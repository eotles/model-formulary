/* Spec evaluation engine — JavaScript mirror of model_formulary/engine.py.
 *
 * Both engines evaluate the same JSON specs (docs/specs.json is generated
 * from the package's built-in specs by `model-formulary build-site`), so the
 * website and the Python package always agree.
 *
 * Note: chained comparisons (a < b < c) are valid in the Python engine but
 * not here — spec formulas must avoid them.
 */
"use strict";

const FORMULARY_FUNCS = {
  ln: Math.log,
  log10: Math.log10,
  exp: Math.exp,
  sqrt: Math.sqrt,
  abs: Math.abs,
  min: Math.min,
  max: Math.max,
  floor: Math.floor,
  ceil: Math.ceil,
  round: Math.round,
  where: (cond, a, b) => (cond ? a : b),
};

function evaluateExpression(expr, env) {
  if (!/^[\w\s+\-*/%().,<>=!]*$/.test(expr)) {
    throw new Error(`unsupported characters in expression: ${expr}`);
  }
  const identifiers = expr.match(/[A-Za-z_]\w*/g) || [];
  for (const id of identifiers) {
    if (!(id in env) && !(id in FORMULARY_FUNCS)) {
      throw new Error(`unknown variable: ${id}`);
    }
  }
  const names = [...Object.keys(FORMULARY_FUNCS), ...Object.keys(env)];
  const values = [...Object.values(FORMULARY_FUNCS), ...Object.values(env)];
  return Function(...names, `"use strict"; return (${expr});`)(...values);
}

function rangePoints(specInput, value) {
  for (const rng of specInput.ranges) {
    if ("min" in rng && !(value >= rng.min)) continue;
    if ("min_gt" in rng && !(value > rng.min_gt)) continue;
    if ("max" in rng && !(value <= rng.max)) continue;
    if ("max_lt" in rng && !(value < rng.max_lt)) continue;
    return rng.points;
  }
  throw new Error(`value ${value} for '${specInput.id}' matched no scoring range`);
}

function inputPoints(specInput, value) {
  if (specInput.type === "boolean") {
    return value ? specInput.points ?? 0 : specInput.points_false ?? 0;
  }
  if (specInput.type === "select") {
    const opt = specInput.options.find((o) => o.value === value);
    if (!opt) throw new Error(`no option '${value}' for '${specInput.id}'`);
    return opt.points;
  }
  if (specInput.type === "number") return rangePoints(specInput, value);
  throw new Error(`unsupported input type '${specInput.type}'`);
}

function interpret(spec, value) {
  for (const band of spec.interpretation || []) {
    if ("min" in band && !(value >= band.min)) continue;
    if ("max" in band && !(value <= band.max)) continue;
    return band;
  }
  return null;
}

function numericEnv(spec, values) {
  const env = {};
  for (const specInput of spec.inputs) {
    let value = values[specInput.id];
    if (specInput.type === "select") {
      const opt = specInput.options.find((o) => o.value === value);
      value = opt ? opt.score ?? opt.points ?? 0 : 0;
    } else if (typeof value === "boolean") {
      value = value ? 1 : 0;
    }
    env[specInput.id] = value;
  }
  return env;
}

/* eslint-disable-next-line no-unused-vars */
function runSpec(spec, values) {
  if (spec.type === "stub") {
    throw new Error(spec.stub_message || `'${spec.id}' is a catalog placeholder.`);
  }
  const warnings = [...(spec.warnings || [])];
  const detail = {};
  let value, unit;

  if (spec.type === "points") {
    const perInput = {};
    for (const specInput of spec.inputs) {
      perInput[specInput.id] = inputPoints(specInput, values[specInput.id]);
    }
    value = Object.values(perInput).reduce((a, b) => a + b, 0);
    value = Math.round(value * 1e6) / 1e6;
    detail.points = perInput;
    unit = spec.result?.unit || "points";
  } else if (spec.type === "formula") {
    const env = numericEnv(spec, values);
    for (const step of spec.formula.steps) {
      env[step.var] = evaluateExpression(step.expr, env);
    }
    value = env[spec.formula.output];
    const precision = spec.formula.precision;
    if (precision !== undefined && precision !== null) {
      value = Math.round(value * 10 ** precision) / 10 ** precision;
    }
    detail.steps = env;
    unit = spec.result?.unit || "";
  } else if (spec.type === "logistic") {
    const env = numericEnv(spec, values);
    let linear = spec.logistic.intercept;
    for (const [feature, coef] of Object.entries(spec.logistic.coefficients)) {
      linear += coef * env[feature];
    }
    value = 1 / (1 + Math.exp(-linear));
    detail.linear_predictor = linear;
    unit = "probability";
  } else {
    throw new Error(`unsupported tool type '${spec.type}'`);
  }

  if (spec.status === "demo") {
    warnings.push(
      "DEMO MODEL: coefficients are illustrative placeholders, NOT the " +
        "published/validated model. Do not use for clinical decisions."
    );
  }

  return {
    value,
    unit,
    interpretation: interpret(spec, value),
    detail,
    warnings,
    disclaimer: spec.disclaimer || null,
  };
}

/* Node export for scripts/parity_check.js; ignored in the browser. */
if (typeof module !== "undefined" && module.exports) {
  module.exports = { runSpec, evaluateExpression, interpret };
}
