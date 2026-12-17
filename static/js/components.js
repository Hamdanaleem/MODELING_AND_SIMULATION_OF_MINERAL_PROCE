/* Reusable UI components for Overview & Machine Workbench pages */

const Components = (() => {
  const GROUPS = [
    { key: "feed", title: "Feed Conditions" },
    { key: "machine", title: "Machine Geometry & Model" },
    { key: "operating", title: "Operating Settings" },
  ];

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderOverview(schemas, onOpenMachine) {
    const groups = ["Comminution", "Classification", "Separation"];
    const sectionsHtml = groups
      .map((grp) => {
        const list = Object.values(schemas).filter((m) => m.group === grp);
        const cards = list
          .map(
            (m) => `
            <article class="machine-card">
              <div>
                <div class="machine-card-top">
                  <h2>${escapeHtml(m.name)}</h2>
                  <span class="badge-sec">${escapeHtml(m.section.split(" ")[1] || m.section)}</span>
                </div>
                <p class="machine-card-desc">${escapeHtml(m.purpose)}</p>
              </div>
              <div class="machine-card-eq">${escapeHtml(m.cardEq)}</div>
              <div class="machine-card-footer">
                <span class="param-unit">${escapeHtml(m.section)}</span>
                <button class="btn btn-primary open-machine-btn" data-machine="${m.id}">Open Simulator</button>
              </div>
            </article>`
          )
          .join("");
        return `
          <section class="overview-section">
            <h2 class="overview-section-title">${escapeHtml(grp)} (${list.length})</h2>
            <div class="cards-grid">${cards}</div>
          </section>`;
      })
      .join("");

    return `
      <div class="overview-header">
        <div>
          <h1>Mineral Processing Unit Simulators</h1>
          <p>Steady-state and kinetic unit operation models implemented strictly from R.P. King, <em>Modeling and Simulation of Mineral Processing Systems</em> (2nd ed.). Select a machine below or from the left navigation rail to run live parametric studies, inspect partition and size curves, and compare scenarios.</p>
        </div>
        <div class="source-pill">8 Book Models | Offline Python + Plotly</div>
      </div>
      ${sectionsHtml}`;
  }

  function renderInputPanel(schema, params, validationErrors) {
    return GROUPS.map((grp) => {
      const grpParams = schema.params.filter((p) => p.group === grp.key);
      if (!grpParams.length) return "";
      const rows = grpParams
        .map((p) => {
          const val = params[p.key];
          const errMsg = validationErrors[p.key] || "";
          let outOfRec = false;
          if (p.type === "range" && typeof val === "number" && p.recMin !== undefined && p.recMax !== undefined) {
            outOfRec = val < p.recMin || val > p.recMax;
          }
          const tooltipHtml = `
            <span class="tooltip-wrap">
              <button type="button" class="tooltip-btn" aria-label="About ${escapeHtml(p.label)}">?</button>
              <span class="tooltip-popover" role="tooltip">${escapeHtml(p.tip)}</span>
            </span>`;

          const isDisabled = schema.id === "jig" && p.stage2Only && Number(params.num_stages) === 1;
          const rowCls = isDisabled ? "param-row is-disabled" : "param-row";
          if (p.type === "select") {
            const opts = p.options
              .map(
                (o) =>
                  `<option value="${escapeHtml(o.value)}" ${String(val) === String(o.value) ? "selected" : ""}>${escapeHtml(o.label)}</option>`
              )
              .join("");
            return `
              <div class="${rowCls}">
                <div class="param-label-row">
                  <div class="param-label-left">
                    <label class="param-label" for="input-${p.key}">${escapeHtml(p.label)}</label>
                    ${tooltipHtml}
                  </div>
                  <span class="param-unit">${escapeHtml(p.unit)}</span>
                </div>
                <select id="input-${p.key}" class="param-select" data-param="${p.key}">${opts}</select>
              </div>`;
          }

          return `
            <div class="${rowCls}">
              <div class="param-label-row">
                <div class="param-label-left">
                  <label class="param-label" for="input-num-${p.key}">${escapeHtml(p.label)}</label>
                  ${tooltipHtml}
                </div>
                <span class="param-unit">${escapeHtml(p.unit)}</span>
              </div>
              <div class="param-controls">
                <input
                  id="input-range-${p.key}"
                  class="param-slider"
                  type="range"
                  min="${p.min}"
                  max="${p.max}"
                  step="${p.step}"
                  value="${val}"
                  data-param="${p.key}"
                  aria-label="${escapeHtml(p.label)} slider"
                />
                <input
                  id="input-num-${p.key}"
                  class="param-number ${errMsg ? "is-invalid" : ""}"
                  type="number"
                  min="${p.min}"
                  max="${p.max}"
                  step="${p.step}"
                  value="${val}"
                  data-param="${p.key}"
                />
              </div>
              ${errMsg ? `<div class="param-error">${escapeHtml(errMsg)}</div>` : ""}
              ${!errMsg && outOfRec ? `<div class="param-hint">Outside typical book range [${p.recMin}, ${p.recMax}] ${escapeHtml(p.unit)}</div>` : ""}
            </div>`;
        })
        .join("");

      return `
        <section class="param-group" data-group="${grp.key}">
          <button type="button" class="param-group-header" aria-expanded="true">
            <span>${escapeHtml(grp.title)} (${grpParams.length})</span>
            <span class="grp-toggle-icon">-</span>
          </button>
          <div class="param-group-body">${rows}</div>
        </section>`;
    }).join("");
  }

  function renderMetrics(schema, result, baselineResult, showCompare) {
    if (!result || !result.metrics) {
      return schema.metrics
        .map(
          (m) => `
          <div class="metric-card">
            <div class="metric-label"><span>${escapeHtml(m.label)}</span></div>
            <div class="metric-value-row"><span class="metric-value">--</span><span class="metric-unit">${escapeHtml(m.unit)}</span></div>
          </div>`
        )
        .join("");
    }
    return schema.metrics
      .map((m) => {
        const raw = result.metrics[m.key];
        const formatted = typeof raw === "number" ? raw.toFixed(m.decimals) : (raw ?? "--");
        let deltaHtml = "";
        if (showCompare && baselineResult && baselineResult.metrics && typeof raw === "number") {
          const baseVal = baselineResult.metrics[m.key];
          if (typeof baseVal === "number") {
            const diff = raw - baseVal;
            const sign = diff >= 0 ? "+" : "";
            deltaHtml = `<span class="metric-delta" title="Delta vs saved baseline">${sign}${diff.toFixed(m.decimals)}</span>`;
          }
        }
        return `
          <div class="metric-card">
            <div class="metric-label"><span>${escapeHtml(m.label)}</span></div>
            <div class="metric-value-row">
              <span class="metric-value">${formatted}</span>
              <span class="metric-unit">${escapeHtml(m.unit)}</span>
              ${deltaHtml}
            </div>
          </div>`;
      })
      .join("");
  }

  function renderTable(schema, result) {
    if (!result || !result.table || !result.table.length) {
      return `<p style="color:var(--text-muted);margin:0;">No simulation data available yet.</p>`;
    }
    const headers = schema.tableCols.map((c) => `<th>${escapeHtml(c.label)}</th>`).join("");
    const rows = result.table
      .map((row) => {
        const cells = schema.tableCols.map((c) => `<td>${row[c.key] ?? "-"}</td>`).join("");
        return `<tr>${cells}</tr>`;
      })
      .join("");
    return `
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr>${headers}</tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>`;
  }

  function renderTheory(schema) {
    const eqCards = schema.theory.equations
      .map(
        (eq) => `
        <div class="eq-card">
          <div class="eq-card-head">
            <span class="eq-name">${escapeHtml(eq.name)}</span>
            <span class="eq-num">${escapeHtml(eq.num)}</span>
          </div>
          <div class="eq-math">${eq.html}</div>
        </div>`
      )
      .join("");
    const notes = schema.theory.notes.map((n) => `<li>${escapeHtml(n)}</li>`).join("");
    return `
      <div class="theory-grid">${eqCards}</div>
      <div class="theory-notes">
        <strong>Model Assumptions &amp; Limitations (${escapeHtml(schema.section)}):</strong>
        <ul>${notes}</ul>
      </div>`;
  }

  function exportCsv(schema, result) {
    if (!result || !result.table || !result.table.length) return;
    const cols = schema.tableCols;
    const lines = [cols.map((c) => `"${c.label}"`).join(",")];
    for (const row of result.table) {
      lines.push(cols.map((c) => row[c.key] ?? "").join(","));
    }
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${schema.id}_simulation.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return {
    renderOverview,
    renderInputPanel,
    renderMetrics,
    renderTable,
    renderTheory,
    exportCsv,
    escapeHtml,
  };
})();
