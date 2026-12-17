/* Offline Plotly.js chart rendering with colour-blind-safe Okabe-Ito palette & baseline comparison */

const ChartEngine = (() => {
  // Okabe-Ito colour-blind-safe palette
  const PALETTE = [
    "#0072B2", // Deep Blue
    "#D55E00", // Vermilion
    "#009E73", // Bluish Green
    "#E69F00", // Amber
    "#CC79A7", // Muted Rose
    "#56B4E9", // Sky Blue
    "#8C564B", // Muted Brown
    "#64748B", // Neutral Slate
    "#111827", // Charcoal
  ];

  function getThemeColors() {
    const styles = getComputedStyle(document.documentElement);
    return {
      text: styles.getPropertyValue("--chart-text").trim() || "#334155",
      grid: styles.getPropertyValue("--chart-grid").trim() || "#E2E8F0",
      surface: styles.getPropertyValue("--bg-surface").trim() || "#FFFFFF",
      baseline: styles.getPropertyValue("--text-muted").trim() || "#64748B",
    };
  }

  function renderChart(containerId, spec, data, baselineData, showCompare, params) {
    const el = document.getElementById(containerId);
    if (!el || typeof Plotly === "undefined") return;

    const theme = getThemeColors();
    const traces = spec.buildTraces(data, PALETTE, params);

    if (showCompare && baselineData) {
      const baseTraces = spec.buildTraces(baselineData, PALETTE, null).map((tr) => ({
        ...tr,
        name: `${tr.name} (Baseline)`,
        line: { ...(tr.line || {}), dash: "dot", width: 1.8, color: theme.baseline },
        marker: tr.marker ? { ...tr.marker, opacity: 0.55 } : undefined,
        opacity: 0.65,
      }));
      traces.push(...baseTraces);
    }

    const isNarrow = window.innerWidth <= 640;
    const layout = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: {
        family: '"Inter", "Segoe UI", system-ui, sans-serif',
        size: isNarrow ? 11 : 12,
        color: theme.text,
      },
      margin: isNarrow ? { l: 46, r: 12, t: 32, b: 42 } : { l: 58, r: 20, t: 36, b: 48 },
      hovermode: "x unified",
      legend: {
        orientation: "h",
        yanchor: "bottom",
        y: 1.02,
        xanchor: "left",
        x: 0,
        font: { size: isNarrow ? 10 : 11 },
      },
      xaxis: {
        title: { text: spec.xTitle, standoff: 10 },
        type: spec.xType || "linear",
        gridcolor: theme.grid,
        zerolinecolor: theme.grid,
        ...(spec.xRange ? { range: spec.xRange } : {}),
      },
      yaxis: {
        title: { text: spec.yTitle, standoff: 8 },
        type: spec.yType || "linear",
        gridcolor: theme.grid,
        zerolinecolor: theme.grid,
        ...(spec.yRange ? { range: spec.yRange } : {}),
      },
      shapes: spec.buildShapes ? spec.buildShapes(data, theme) : [],
      annotations: spec.buildAnnotations ? spec.buildAnnotations(data, theme) : [],
    };

    const config = {
      responsive: true,
      displaylogo: false,
      modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d"],
    };

    Plotly.react(el, traces, layout, config);
  }

  function exportPng(containerId, filename) {
    const el = document.getElementById(containerId);
    if (!el || typeof Plotly === "undefined") return;
    const theme = getThemeColors();
    Plotly.relayout(el, { paper_bgcolor: theme.surface, plot_bgcolor: theme.surface })
      .then(() => Plotly.downloadImage(el, { format: "png", width: 1100, height: 650, filename }))
      .finally(() => Plotly.relayout(el, { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)" }));
  }

  function resizeAll() {
    if (typeof Plotly === "undefined") return;
    document.querySelectorAll(".chart-box").forEach((el) => {
      if (el.data) Plotly.Plots.resize(el);
    });
  }

  return { PALETTE, renderChart, exportPng, resizeAll };
})();
