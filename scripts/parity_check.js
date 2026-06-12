/* Verifies docs/engine.js produces the same golden values as the Python
 * engine (tests/test_tools.py). Run from the repo root: node scripts/parity_check.js
 */
"use strict";

const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const { runSpec } = require(path.join(root, "docs", "engine.js"));
const specs = JSON.parse(fs.readFileSync(path.join(root, "docs", "specs.json"), "utf8"));
const byId = Object.fromEntries(specs.map((s) => [s.id, s]));

const cases = [
  ["cha2ds2_vasc", { age: "ge75", sex_female: true, chf: true, htn: true, stroke_tia_te: true, vascular_disease: true, diabetes: true }, 9],
  ["cha2ds2_vasc", { age: "65_74", sex_female: true, chf: false, htn: true, stroke_tia_te: false, vascular_disease: false, diabetes: true }, 4],
  ["lrinec", { crp: 160, wbc: 26, hemoglobin: 10, sodium: 130, creatinine: 2, glucose: 200 }, 13],
  ["lrinec", { crp: 150, wbc: 15, hemoglobin: 13.5, sodium: 135, creatinine: 1.6, glucose: 180 }, 6],
  ["wells_pe", { dvt_signs: true, pe_most_likely: true, tachycardia: true, immobilization: false, previous_pe_dvt: false, hemoptysis: false, malignancy: false }, 7.5],
  ["curb65", { confusion: true, bun_elevated: true, rr_ge30: true, low_bp: true, age_ge65: true }, 5],
  ["news2", { respiratory_rate: 22, spo2: 93, supplemental_o2: true, temperature: 39.5, systolic_bp: 95, heart_rate: 115, consciousness: "cvpu" }, 15],
  ["news2", { respiratory_rate: 21, spo2: 95, supplemental_o2: false, temperature: 38.0, systolic_bp: 111, heart_rate: 91, consciousness: "alert" }, 4],
  ["gcs", { eye: "spontaneous", verbal: "oriented", motor: "obeys" }, 15],
  ["meld_na", { creatinine: 1.2, bilirubin: 2.5, inr: 1.4, sodium: 131, dialysis: false }, 20],
  ["meld_na", { creatinine: 0.8, bilirubin: 0.5, inr: 0.9, sodium: 140, dialysis: false }, 6],
  ["meld_na", { creatinine: 0.8, bilirubin: 1.0, inr: 1.0, sodium: 137, dialysis: true }, 20],
  ["cockcroft_gault", { age: 60, weight: 72, creatinine: 1.0, sex_female: true }, 68.0],
  ["fib4", { age: 60, ast: 80, alt: 64, platelets: 100 }, 6.0],
];

let failures = 0;
for (const [id, inputs, expected] of cases) {
  const result = runSpec(byId[id], inputs);
  const ok = Math.abs(result.value - expected) < 1e-9;
  if (!ok) {
    failures += 1;
    console.error(`FAIL ${id}: expected ${expected}, got ${result.value}`);
  }
}

// Demo models must emit warnings; stubs must refuse to run.
const mcures = runSpec(byId.mcures, { age: 70, respiratory_rate: 24, spo2: 91, heart_rate: 105, supplemental_o2: true });
if (!(mcures.value > 0 && mcures.value < 1) || !mcures.warnings.some((w) => w.includes("DEMO MODEL"))) {
  failures += 1;
  console.error("FAIL mcures: expected probability with DEMO warning");
}
try {
  runSpec(byId.ecart, {});
  failures += 1;
  console.error("FAIL ecart: stub should throw");
} catch (e) {
  /* expected */
}

if (failures) {
  console.error(`${failures} parity failure(s)`);
  process.exit(1);
}
console.log(`parity OK: ${cases.length + 2} checks across ${specs.length} specs`);
