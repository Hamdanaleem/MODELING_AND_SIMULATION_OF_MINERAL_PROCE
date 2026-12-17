/* Main application state, routing, live simulation loop, and theme/scenario management */

(() => {
  const state = {
    route: "overview",
    activeTab: "charts",
    theme: localStorage.getItem("modsim_theme") || "light",
    paramsByMachine: {},
    resultsByMachine: {},
    baselineByMachine: {},
    compareByMachine: {},
    errorsByMachine: {},
    apiError: null,
    debounceTimer: null,
  };

  // Initialize default parameters per machine
  for (const [id, schema] of Object.entries(MachineSchemas)) {
    const defaults = {};
    for (const p of schema.params) defaults[p.key] = p.default;
    state.paramsByMachine[id] = defaults;
    state.errorsByMachine[id] = {};
    state.compareByMachine[id] = false;
  }

  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("modsim_theme", theme);
    const label = document.getElementById("theme-label");
    if (label) label.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
    if (state.route !== "overview" && state.activeTab === "charts") {
      renderChartsOnly();
    }
  }

  function setLoading(isLoading) {
    const pill = document.getElementById("loading-pill");
    if (pill) pill.classList.toggle("hidden", !isLoading);
  }

  function updateToolbar() {
    const toolbar = document.getElementById("machine-toolbar-actions");
    const crumb = document.getElementById("topbar-breadcrumb");
    const presetSel = document.getElementById("preset-select");
    const cmpBtn = document.getElementById("btn-compare");

    if (state.route === "overview") {
      toolbar.classList.add("hidden");
      crumb.textContent = "Flowsheet Overview";
      return;
    }

    const schema = MachineSchemas[state.route];
    toolbar.classList.remove("hidden");
    crumb.textContent = `${schema.group} / ${schema.name}`;

    presetSel.innerHTML = `<option value="">Load Preset Scenario...</option>` +
      schema.presets.map((pr) => `<option value="${pr.id}">${Components.escapeHtml(pr.label)}</option>`).join("");

    const hasBase = Boolean(state.baselineByMachine[state.route]);
    const cmpOn = Boolean(state.compareByMachine[state.route]);
    cmpBtn.disabled = !hasBase;
    cmpBtn.classList.toggle("btn-active", cmpOn && hasBase);
    cmpBtn.textContent = cmpOn && hasBase ? "Compare: On" : "Compare: Off";
  }

  function renderNavActive() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.route === state.route);
    });
  }

  function validateLocal(schema, params) {
    const errs = {};
    for (const p of schema.params) {
      if (p.type === "range") {
        const v = Number(params[p.key]);
        if (!Number.isFinite(v) || v < p.min || v > p.max) {
          errs[p.key] = `Must be between ${p.min} and ${p.max} ${p.unit}`;
        }
      }
    }
    if (schema.id === "jaw_crusher" && params.css_mm >= params.oss_mm) {
      errs.css_mm = "CSS must be smaller than OSS";
    }
    if (schema.id === "ball_mill") {
      if (params.ball_filling > params.total_charge_filling) errs.ball_filling = "Cannot exceed total charge filling Jt";
      if (params.centerline_length_m < params.belly_length_m) errs.centerline_length_m = "Lc must be >= belly length L";
      if (params.trunnion_diameter_m >= params.diameter_m) errs.trunnion_diameter_m = "Dt must be < diameter Dm";
    }
    if (schema.id === "hydrocyclone") {
      if (params.spigot_diameter_m >= params.vortex_finder_m) errs.spigot_diameter_m = "Du must be < vortex finder Do";
      if (params.vortex_finder_m >= params.cyclone_diameter_m) errs.vortex_finder_m = "Do must be < cyclone diameter Dc";
    }
    if (schema.id === "shaking_table" && (params.alpha_short_sinks + params.beta_short_floats) >= 0.95) {
      errs.alpha_short_sinks = "alpha + beta must be < 0.95";
    }
    if (schema.id === "drum_magnetic" && params.middling_splitter_deg <= params.tailing_splitter_deg) {
      errs.middling_splitter_deg = "phiC must exceed phiT";
    }
    if (schema.id === "flotation" && params.d_pmax_um <= params.d_pm_um) {
      errs.d_pmax_um = "dp max must exceed dpm";
    }
    state.errorsByMachine[schema.id] = errs;
    return Object.keys(errs).length === 0;
  }

  function renderChartsOnly() {
    const id = state.route;
    if (id === "overview") return;
    const schema = MachineSchemas[id];
    const res = state.resultsByMachine[id];
    const params = state.paramsByMachine[id];
    if (!res) return;
    const base = state.baselineByMachine[id] || null;
    const cmp = Boolean(state.compareByMachine[id]);
    for (const ch of schema.charts) {
      ChartEngine.renderChart(`plotly-${ch.id}`, ch, res, base, cmp, params);
    }
  }

  function updateResultsDom() {
    const id = state.route;
    if (id === "overview") return;
    const schema = MachineSchemas[id];
    const params = state.paramsByMachine[id];
    const res = state.resultsByMachine[id];
    const base = state.baselineByMachine[id] || null;
    const cmp = Boolean(state.compareByMachine[id]);

    // Banners (API error + model advisory warnings)
    const bannerZone = document.getElementById("banner-zone");
    if (bannerZone) {
      let html = "";
      if (state.apiError) {
        html += `<div class="banner banner-error" role="alert"><strong>Validation / Solver Error:</strong> ${Components.escapeHtml(state.apiError)}</div>`;
      }
      if (res && res.warnings && res.warnings.length) {
        const items = res.warnings.map((w) => `<div>&bull; ${Components.escapeHtml(w.message)}</div>`).join("");
        html += `<div class="banner banner-warn" role="status"><strong>Engineering Advisory:</strong>${items}</div>`;
      }
      bannerZone.innerHTML = html;
    }

    const metricsEl = document.getElementById("metrics-strip");
    if (metricsEl) metricsEl.innerHTML = Components.renderMetrics(schema, res, base, cmp);

    const schemEl = document.getElementById("schematic-svg-wrap");
    if (schemEl) schemEl.innerHTML = Schematics.render(id, params, res);

    const mbBadge = document.getElementById("mass-balance-badge");
    if (mbBadge && res && res.metrics && res.metrics.mass_balance_error_pct !== undefined) {
      mbBadge.textContent = `Mass Balance Error: ${res.metrics.mass_balance_error_pct.toFixed(4)}%`;
    }

    const tablePanel = document.getElementById("tab-panel-table");
    if (tablePanel && state.activeTab === "table") {
      tablePanel.innerHTML = Components.renderTable(schema, res);
    }
    if (state.activeTab === "charts") {
      renderChartsOnly();
    }
  }

  async function runSimulation(machineId) {
    const schema = MachineSchemas[machineId];
    const params = state.paramsByMachine[machineId];
    if (!validateLocal(schema, params)) {
      state.apiError = "One or more inputs violate physical domain constraints (see highlighted fields).";
      if (state.route === machineId) updateResultsDom();
      return;
    }

    setLoading(true);
    try {
      const data = await ApiClient.simulate(machineId, params);
      state.apiError = null;
      state.resultsByMachine[machineId] = data;
      if (state.route === machineId) {
        updateResultsDom();
      }
    } catch (err) {
      if (err.name === "AbortError") return;
      state.apiError = err.message || "Simulation failed";
      if (state.route === machineId) updateResultsDom();
    } finally {
      setLoading(false);
    }
  }

  function scheduleSimulation(machineId, immediate = false) {
    clearTimeout(state.debounceTimer);
    if (immediate) {
      runSimulation(machineId);
    } else {
      state.debounceTimer = setTimeout(() => runSimulation(machineId), 110);
    }
  }

  function renderMachinePage(machineId) {
    const schema = MachineSchemas[machineId];
    const params = state.paramsByMachine[machineId];
    const errs = state.errorsByMachine[machineId] || {};
    const ws = document.getElementById("workspace");

    const chartCards = schema.charts
      .map(
        (ch) => `
        <div class="chart-card">
          <div class="chart-card-header">
            <span class="chart-title">${Components.escapeHtml(ch.title)}</span>
            <button type="button" class="btn btn-secondary chart-png-btn" data-chart-id="plotly-${ch.id}" data-chart-name="${schema.id}_${ch.id}">PNG</button>
          </div>
          <div id="plotly-${ch.id}" class="chart-box"></div>
        </div>`
      )
      .join("");

    ws.innerHTML = `
      <div class="machine-header">
        <div>
          <h1>${Components.escapeHtml(schema.name)}</h1>
          <p class="machine-purpose">${Components.escapeHtml(schema.purpose)}</p>
        </div>
        <div class="source-pill">R.P. King (2nd ed.) &middot; ${Components.escapeHtml(schema.section)}</div>
      </div>

      <div class="mobile-jump-bar" aria-label="Quick section jump">
        <button type="button" class="mobile-jump-btn is-active" data-jump="input-panel">Parameters</button>
        <button type="button" class="mobile-jump-btn" data-jump="metrics-strip">KPIs &amp; Flow</button>
        <button type="button" class="mobile-jump-btn" data-jump="tabs-section">Charts &amp; Data</button>
      </div>

      <div id="banner-zone"></div>

      <div class="workbench-grid">
        <aside class="input-panel" id="input-panel" aria-label="Model Parameters">
          ${Components.renderInputPanel(schema, params, errs)}
        </aside>

        <section class="results-canvas" aria-label="Simulation Results">
          <div class="metrics-grid" id="metrics-strip"></div>

          <div class="schematic-panel">
            <div class="schematic-header">
              <span class="panel-title">Process Flow Schematic</span>
              <span class="mass-badge" id="mass-balance-badge">Mass Balance: Ready</span>
            </div>
            <div class="schematic-svg-wrap" id="schematic-svg-wrap"></div>
          </div>

          <div class="tabs-container" id="tabs-section">
            <div class="tabs-bar">
              <div class="tabs-list" role="tablist">
                <button class="tab-btn ${state.activeTab === "charts" ? "is-active" : ""}" role="tab" data-tab="charts">Performance Charts</button>
                <button class="tab-btn ${state.activeTab === "table" ? "is-active" : ""}" role="tab" data-tab="table">Data Table</button>
                <button class="tab-btn ${state.activeTab === "theory" ? "is-active" : ""}" role="tab" data-tab="theory">Theory &amp; Equations</button>
              </div>
              <span class="param-unit">${state.compareByMachine[machineId] && state.baselineByMachine[machineId] ? "Comparing vs Saved Baseline (dotted)" : ""}</span>
            </div>

            <div id="tab-panel-charts" class="tab-panel ${state.activeTab === "charts" ? "" : "hidden"}">
              <div class="charts-grid">${chartCards}</div>
            </div>
            <div id="tab-panel-table" class="tab-panel ${state.activeTab === "table" ? "" : "hidden"}"></div>
            <div id="tab-panel-theory" class="tab-panel ${state.activeTab === "theory" ? "" : "hidden"}">
              ${Components.renderTheory(schema)}
            </div>
          </div>
        </section>
      </div>`;

    bindMachineEvents(schema);

    if (state.resultsByMachine[machineId]) {
      updateResultsDom();
    } else {
      runSimulation(machineId);
    }
  }

  function bindMachineEvents(schema) {
    const inputPanel = document.getElementById("input-panel");
    const id = schema.id;

    const handleParamChange = (key, rawVal, isSlider) => {
      const paramDef = schema.params.find((p) => p.key === key);
      if (!paramDef) return;
      const val = paramDef.type === "select" ? (typeof paramDef.default === "number" ? Number(rawVal) : rawVal) : Number(rawVal);
      state.paramsByMachine[id][key] = val;

      // Special case: Jaw Crusher material_type auto-sets p_t_pct from Table 5.3
      if (id === "jaw_crusher" && key === "material_type") {
        const opt = paramDef.options.find((o) => o.value === val);
        if (opt && opt.pt !== undefined) {
          state.paramsByMachine[id].p_t_pct = opt.pt;
          const ptRange = document.getElementById("input-range-p_t_pct");
          const ptNum = document.getElementById("input-num-p_t_pct");
          if (ptRange) ptRange.value = opt.pt;
          if (ptNum) ptNum.value = opt.pt;
        }
      }

      // Keep paired slider/number box synchronized
      if (paramDef.type === "range") {
        const sEl = document.getElementById(`input-range-${key}`);
        const nEl = document.getElementById(`input-num-${key}`);
        if (isSlider && nEl) nEl.value = rawVal;
        if (!isSlider && sEl && Number.isFinite(val)) sEl.value = val;
      }

      // Re-render Jig input panel when stage count toggles so Stage 2 rows enable/disable cleanly
      if (id === "jig" && key === "num_stages") {
        inputPanel.innerHTML = Components.renderInputPanel(schema, state.paramsByMachine[id], state.errorsByMachine[id]);
        bindMachineEvents(schema);
      }

      // Re-render inline validation hints without losing focus
      const valid = validateLocal(schema, state.paramsByMachine[id]);
      if (!isSlider && !valid) {
        inputPanel.innerHTML = Components.renderInputPanel(schema, state.paramsByMachine[id], state.errorsByMachine[id]);
        bindMachineEvents(schema);
      }
      scheduleSimulation(id, !isSlider);
    };

    inputPanel.querySelectorAll(".param-group-header").forEach((hdr) => {
      hdr.addEventListener("click", () => {
        const grp = hdr.closest(".param-group");
        const collapsed = grp.classList.toggle("is-collapsed");
        hdr.setAttribute("aria-expanded", String(!collapsed));
        const icon = hdr.querySelector(".grp-toggle-icon");
        if (icon) icon.textContent = collapsed ? "+" : "-";
      });
    });

    inputPanel.addEventListener("input", (e) => {
      const key = e.target.dataset.param;
      if (!key) return;
      if (e.target.type === "range") {
        handleParamChange(key, e.target.value, true);
      }
    });

    inputPanel.addEventListener("change", (e) => {
      const key = e.target.dataset.param;
      if (!key) return;
      handleParamChange(key, e.target.value, false);
    });

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeTab = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("is-active", b.dataset.tab === state.activeTab));
        document.getElementById("tab-panel-charts").classList.toggle("hidden", state.activeTab !== "charts");
        document.getElementById("tab-panel-table").classList.toggle("hidden", state.activeTab !== "table");
        document.getElementById("tab-panel-theory").classList.toggle("hidden", state.activeTab !== "theory");
        if (state.activeTab === "table") {
          document.getElementById("tab-panel-table").innerHTML = Components.renderTable(schema, state.resultsByMachine[id]);
        } else if (state.activeTab === "charts") {
          renderChartsOnly();
        }
      });
    });

    document.querySelectorAll(".chart-png-btn").forEach((btn) => {
      btn.addEventListener("click", () => ChartEngine.exportPng(btn.dataset.chartId, btn.dataset.chartName));
    });

    document.querySelectorAll(".mobile-jump-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".mobile-jump-btn").forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        const target = document.getElementById(btn.dataset.jump);
        if (target) {
          const topbarH = document.querySelector(".topbar")?.offsetHeight || 60;
          const y = target.getBoundingClientRect().top + window.scrollY - topbarH - 10;
          window.scrollTo({ top: Math.max(0, y), behavior: "smooth" });
        }
      });
    });

    inputPanel.querySelectorAll(".tooltip-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const wrap = btn.closest(".tooltip-wrap");
        const wasOpen = wrap.classList.contains("is-open");
        document.querySelectorAll(".tooltip-wrap.is-open").forEach((w) => w.classList.remove("is-open"));
        if (!wasOpen) wrap.classList.add("is-open");
      });
    });
  }

  function navigate(route) {
    state.route = route;
    renderNavActive();
    updateToolbar();
    closeMobileSidebar();

    if (route === "overview") {
      const ws = document.getElementById("workspace");
      ws.innerHTML = Components.renderOverview(MachineSchemas, navigate);
      ws.querySelectorAll(".open-machine-btn").forEach((btn) => {
        btn.addEventListener("click", () => navigate(btn.dataset.machine));
      });
    } else {
      renderMachinePage(route);
    }
  }

  function closeMobileSidebar() {
    document.getElementById("sidebar").classList.remove("is-open");
    document.getElementById("sidebar-backdrop").classList.add("hidden");
    const tgl = document.getElementById("menu-toggle");
    if (tgl) tgl.setAttribute("aria-expanded", "false");
  }

  function initGlobalEvents() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => navigate(btn.dataset.route));
    });

    document.getElementById("btn-theme").addEventListener("click", () => {
      applyTheme(state.theme === "dark" ? "light" : "dark");
    });

    document.getElementById("menu-toggle").addEventListener("click", () => {
      const sb = document.getElementById("sidebar");
      const open = !sb.classList.contains("is-open");
      sb.classList.toggle("is-open", open);
      document.getElementById("sidebar-backdrop").classList.toggle("hidden", !open);
      document.getElementById("menu-toggle").setAttribute("aria-expanded", String(open));
    });

    document.getElementById("sidebar-backdrop").addEventListener("click", closeMobileSidebar);
    const sbClose = document.getElementById("sidebar-close");
    if (sbClose) sbClose.addEventListener("click", closeMobileSidebar);

    document.addEventListener("click", () => {
      document.querySelectorAll(".tooltip-wrap.is-open").forEach((w) => w.classList.remove("is-open"));
    });

    let resizeTimer = null;
    window.addEventListener("resize", () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => ChartEngine.resizeAll(), 140);
    });

    document.getElementById("preset-select").addEventListener("change", (e) => {
      const pid = e.target.value;
      const mid = state.route;
      if (!pid || mid === "overview") return;
      const preset = MachineSchemas[mid].presets.find((pr) => pr.id === pid);
      if (!preset) return;
      state.paramsByMachine[mid] = { ...state.paramsByMachine[mid], ...preset.values };
      state.errorsByMachine[mid] = {};
      state.apiError = null;
      renderMachinePage(mid);
      runSimulation(mid);
    });

    document.getElementById("btn-reset").addEventListener("click", () => {
      const mid = state.route;
      if (mid === "overview") return;
      const defaults = {};
      for (const p of MachineSchemas[mid].params) defaults[p.key] = p.default;
      state.paramsByMachine[mid] = defaults;
      state.errorsByMachine[mid] = {};
      state.apiError = null;
      renderMachinePage(mid);
      runSimulation(mid);
    });

    document.getElementById("btn-save-baseline").addEventListener("click", () => {
      const mid = state.route;
      if (mid === "overview" || !state.resultsByMachine[mid]) return;
      state.baselineByMachine[mid] = JSON.parse(JSON.stringify(state.resultsByMachine[mid]));
      state.compareByMachine[mid] = true;
      updateToolbar();
      renderMachinePage(mid);
    });

    document.getElementById("btn-compare").addEventListener("click", () => {
      const mid = state.route;
      if (mid === "overview" || !state.baselineByMachine[mid]) return;
      state.compareByMachine[mid] = !state.compareByMachine[mid];
      updateToolbar();
      renderMachinePage(mid);
    });

    document.getElementById("btn-export-csv").addEventListener("click", () => {
      const mid = state.route;
      if (mid === "overview") return;
      Components.exportCsv(MachineSchemas[mid], state.resultsByMachine[mid]);
    });

    document.getElementById("btn-export-png").addEventListener("click", () => {
      const mid = state.route;
      if (mid === "overview") return;
      const firstChart = MachineSchemas[mid].charts[0];
      if (firstChart) ChartEngine.exportPng(`plotly-${firstChart.id}`, `${mid}_${firstChart.id}`);
    });
  }

  async function boot() {
    const urlParams = new URLSearchParams(window.location.search);
    const qTheme = urlParams.get("theme");
    const qMachine = urlParams.get("machine");
    const qTab = urlParams.get("tab");
    if (qTheme === "light" || qTheme === "dark") {
      state.theme = qTheme;
    }
    if (qTab && ["charts", "table", "theory"].includes(qTab)) {
      state.activeTab = qTab;
    }
    applyTheme(state.theme);
    initGlobalEvents();
    try {
      await ApiClient.fetchHealth();
    } catch (_) {
      const dot = document.getElementById("backend-status-dot");
      const txt = document.getElementById("backend-status-text");
      if (dot) dot.style.background = "var(--error-border)";
      if (txt) txt.textContent = "Backend Offline";
    }
    const initialRoute = qMachine && MachineSchemas[qMachine] ? qMachine : "overview";
    navigate(initialRoute);
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
