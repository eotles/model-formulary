/* Model Formulary single-page app: hash-routed index + tool pages. */
"use strict";

const CATEGORY_LABELS = {
  cardiology: "Cardiology",
  pulmonology: "Pulmonology",
  hematology: "Hematology",
  hepatology: "Hepatology",
  nephrology: "Nephrology",
  neurology: "Neurology",
  pediatrics: "Pediatrics",
  infectious_disease: "Infectious Disease",
  critical_care: "Critical Care",
  deterioration: "Deterioration / ML",
  other: "Other",
};

const state = { specs: [], search: "", category: "all", values: {} };
const app = document.getElementById("app");

async function boot() {
  try {
    const response = await fetch("specs.json");
    state.specs = await response.json();
  } catch (err) {
    app.innerHTML = `<p class="loading">Failed to load specs.json — if you opened this file directly, serve the directory instead (e.g. <code>python -m http.server</code>). (${err})</p>`;
    return;
  }
  window.addEventListener("hashchange", render);
  render();
}

function render() {
  const hash = location.hash.replace(/^#\/?/, "");
  if (hash.startsWith("tool/")) {
    const spec = state.specs.find((s) => s.id === hash.slice(5));
    if (spec) return renderTool(spec);
  }
  renderIndex();
}

/* ---------- index ---------- */

function renderIndex() {
  document.title = "Model Formulary";
  const categories = ["all", ...new Set(state.specs.map((s) => s.category || "other"))];
  app.innerHTML = `
    <div class="search-row">
      <input id="search" type="search" placeholder="Search ${state.specs.length} tools — e.g. stroke, sepsis, liver…" value="${escapeHtml(state.search)}" />
    </div>
    <div class="chips">
      ${categories
        .map(
          (c) =>
            `<button class="chip ${state.category === c ? "active" : ""}" data-category="${c}">
              ${c === "all" ? "All" : CATEGORY_LABELS[c] || c}
            </button>`
        )
        .join("")}
    </div>
    <div class="card-grid" id="grid"></div>
  `;
  document.getElementById("search").addEventListener("input", (e) => {
    state.search = e.target.value;
    renderGrid();
  });
  document.querySelectorAll(".chip").forEach((chip) =>
    chip.addEventListener("click", () => {
      state.category = chip.dataset.category;
      renderIndex();
    })
  );
  renderGrid();
}

function renderGrid() {
  const needle = state.search.trim().toLowerCase();
  const matches = state.specs.filter((spec) => {
    if (state.category !== "all" && (spec.category || "other") !== state.category) return false;
    if (!needle) return true;
    return (spec.name + " " + spec.id + " " + (spec.description || "")).toLowerCase().includes(needle);
  });
  document.getElementById("grid").innerHTML =
    matches
      .map(
        (spec) => `
      <a class="tool-card" href="#/tool/${spec.id}">
        <h3>${escapeHtml(spec.name)}</h3>
        <p>${escapeHtml(truncate(spec.description || "", 130))}</p>
        <div class="card-meta">
          <span class="tag">${CATEGORY_LABELS[spec.category] || spec.category || "other"}</span>
          ${spec.status === "demo" ? '<span class="tag demo">Demo</span>' : ""}
          ${spec.status === "proprietary" ? '<span class="tag proprietary">License required</span>' : ""}
        </div>
      </a>`
      )
      .join("") || '<p class="loading">No tools match.</p>';
}

/* ---------- tool page ---------- */

function renderTool(spec) {
  document.title = `${spec.name} — Model Formulary`;
  state.values = {};
  for (const input of spec.inputs || []) {
    if (input.type === "boolean") state.values[input.id] = false;
  }

  const banners = [];
  if (spec.status === "demo") {
    banners.push(
      `<div class="demo-banner"><strong>Demo model.</strong> Coefficients are illustrative placeholders, not the published/validated model. Never use for clinical decisions.</div>`
    );
  }
  if (spec.type === "stub") {
    banners.push(`<div class="stub-banner">${escapeHtml(spec.stub_message || "Catalog entry only.")}</div>`);
  }

  app.innerHTML = `
    <a class="back-link" href="#/">← All tools</a>
    <div class="tool-page">
      <section class="panel">
        <h1>${escapeHtml(spec.name)}</h1>
        <p class="tool-desc">${escapeHtml(spec.description || "")}</p>
        ${banners.join("")}
        <form id="tool-form">${(spec.inputs || []).map(renderField).join("")}</form>
        <div class="meta-block">
          ${spec.citation ? `<h4>Reference</h4><p>${escapeHtml(spec.citation)}</p>` : ""}
          <h4>Use programmatically</h4>
          <pre class="snippet">pip install model-formulary
model-formulary run ${spec.id} --json '{...}'
model-formulary mcp   # serve all tools over MCP</pre>
        </div>
      </section>
      <aside class="panel result-panel" id="result-panel">
        <p class="result-empty">Fill in all fields to compute the result.</p>
      </aside>
    </div>
  `;

  if (spec.type !== "stub") {
    wireForm(spec);
    compute(spec);
  }
}

function renderField(input) {
  const help = input.help ? `<div class="help">${escapeHtml(input.help)}</div>` : "";
  if (input.type === "boolean") {
    return `
      <div class="field" data-input="${input.id}">
        <label>${escapeHtml(input.label)}</label>
        <div class="segmented">
          <button type="button" data-value="false" class="selected">No</button>
          <button type="button" data-value="true">Yes</button>
        </div>
        ${help}
      </div>`;
  }
  if (input.type === "select") {
    return `
      <div class="field" data-input="${input.id}">
        <label>${escapeHtml(input.label)}</label>
        <select>
          <option value="" disabled selected>Select…</option>
          ${input.options
            .map((o) => `<option value="${escapeHtml(o.value)}">${escapeHtml(o.label)}</option>`)
            .join("")}
        </select>
        ${help}
      </div>`;
  }
  const unit = input.unit ? `<span class="unit-suffix">${escapeHtml(input.unit)}</span>` : "";
  const bounds = [input.min != null ? `min="${input.min}"` : "", input.max != null ? `max="${input.max}"` : ""].join(" ");
  return `
    <div class="field" data-input="${input.id}">
      <label>${escapeHtml(input.label)} ${unit}</label>
      <input type="number" step="any" ${bounds} placeholder="${input.unit || ""}" />
      ${help}
    </div>`;
}

function wireForm(spec) {
  for (const input of spec.inputs || []) {
    const field = document.querySelector(`[data-input="${input.id}"]`);
    if (input.type === "boolean") {
      field.querySelectorAll("button").forEach((button) =>
        button.addEventListener("click", () => {
          field.querySelectorAll("button").forEach((b) => b.classList.remove("selected"));
          button.classList.add("selected");
          state.values[input.id] = button.dataset.value === "true";
          compute(spec);
        })
      );
    } else if (input.type === "select") {
      field.querySelector("select").addEventListener("change", (e) => {
        state.values[input.id] = e.target.value;
        compute(spec);
      });
    } else {
      field.querySelector("input").addEventListener("input", (e) => {
        state.values[input.id] = e.target.value === "" ? undefined : Number(e.target.value);
        compute(spec);
      });
    }
  }
}

function compute(spec) {
  const panel = document.getElementById("result-panel");
  for (const input of spec.inputs || []) {
    const v = state.values[input.id];
    if (v === undefined || v === "" || (typeof v === "number" && !Number.isFinite(v))) {
      panel.innerHTML = '<p class="result-empty">Fill in all fields to compute the result.</p>';
      return;
    }
    if (input.type === "number") {
      if ((input.min != null && v < input.min) || (input.max != null && v > input.max)) {
        panel.innerHTML = `<p class="result-empty">"${escapeHtml(input.label)}" must be between ${input.min} and ${input.max}.</p>`;
        return;
      }
    }
  }
  let result;
  try {
    result = runSpec(spec, state.values);
  } catch (err) {
    panel.innerHTML = `<p class="result-empty">${escapeHtml(String(err.message || err))}</p>`;
    return;
  }
  const display =
    result.unit === "probability"
      ? `${(result.value * 100).toFixed(1)}<span class="result-unit">%</span>`
      : `${result.value}<span class="result-unit">${escapeHtml(result.unit)}</span>`;
  panel.innerHTML = `
    <div class="result-value">${display}</div>
    ${result.interpretation ? `<div class="result-risk">${escapeHtml(result.interpretation.risk || "")}</div>` : ""}
    ${result.interpretation && result.interpretation.text ? `<div class="result-text">${escapeHtml(result.interpretation.text)}</div>` : ""}
    ${result.warnings.map((w) => `<div class="result-warning">${escapeHtml(w)}</div>`).join("")}
    ${result.disclaimer ? `<div class="meta-block"><p>${escapeHtml(result.disclaimer)}</p></div>` : ""}
  `;
}

/* ---------- utils ---------- */

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function truncate(text, n) {
  return text.length > n ? text.slice(0, n - 1) + "…" : text;
}

boot();
