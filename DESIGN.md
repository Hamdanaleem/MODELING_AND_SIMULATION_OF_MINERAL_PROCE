# Design System — Mineral Processing Simulation Workbench

## 1. Design Principles
- **Commercial engineering tool aesthetic**: Dense, high-clarity technical interface inspired by process simulation software (ModSim / JKSimMet / Aspen). No emojis, no decorative gradients, no marketing fluff.
- **Restrained palette with a single accent**: Neutral cool-slate surfaces paired with one cobalt engineering accent (`#0F62FE` light / `#4F8BFF` dark). Semantic status colours are reserved strictly for warnings, validation errors, and positive/negative scenario deltas.
- **Numeric precision**: All metrics, inputs, and table columns use `font-variant-numeric: tabular-nums` so live slider updates never jitter horizontally.

---

## 2. Colour Tokens

### Light Theme (`[data-theme="light"]`, default)
| Token | Value | Usage |
|---|---|---|
| `--bg-app` | `#F4F6F9` | Page canvas |
| `--bg-surface` | `#FFFFFF` | Cards, panels, topbar, sidebar |
| `--bg-elevated` | `#F8FAFC` | Secondary wells, schematic background, table headers |
| `--bg-input` | `#FFFFFF` | Numeric inputs, selects |
| `--border-subtle` | `#E2E8F0` | Card/panel hairlines (1 px) |
| `--border-strong` | `#CBD5E1` | Input borders, dividers |
| `--text-primary` | `#0F172A` | Headings, primary values |
| `--text-secondary` | `#334155` | Labels, body copy |
| `--text-muted` | `#64748B` | Units, citations, axis subtitles |
| `--accent` | `#0F62FE` | Active nav, primary CTA, slider thumb, focus ring |
| `--accent-hover` | `#0353E9` | Hover state |
| `--accent-soft` | `#EDF4FF` | Selected nav pill, subtle highlight |
| `--warn-bg` | `#FFFBEB` | Range warning banner |
| `--warn-border` | `#F59E0B` | Warning accent border |
| `--warn-text` | `#92400E` | Warning copy |
| `--error-bg` | `#FEF2F2` | Validation error banner |
| `--error-border` | `#EF4444` | Invalid input border |
| `--error-text` | `#991B1B` | Error copy |
| `--ok-text` | `#047857` | Mass-balance closed badge |

### Dark Theme (`[data-theme="dark"]`)
| Token | Value | Usage |
|---|---|---|
| `--bg-app` | `#0D1117` | Page canvas |
| `--bg-surface` | `#161B22` | Cards, panels, topbar, sidebar |
| `--bg-elevated` | `#1C222B` | Secondary wells, schematic background, table headers |
| `--bg-input` | `#0D1117` | Numeric inputs, selects |
| `--border-subtle` | `#262E3A` | Card/panel hairlines |
| `--border-strong` | `#364152` | Input borders, dividers |
| `--text-primary` | `#F1F5F9` | Headings, primary values |
| `--text-secondary` | `#CBD5E1` | Labels, body copy |
| `--text-muted` | `#8B949E` | Units, citations |
| `--accent` | `#4F8BFF` | Active nav, CTA, slider thumb |
| `--accent-hover` | `#6EA0FF` | Hover state |
| `--accent-soft` | `#172542` | Selected nav pill |
| `--warn-bg` | `#2A210D` | Warning banner |
| `--warn-border` | `#D97706` | Warning border |
| `--warn-text` | `#FCD34D` | Warning copy |
| `--error-bg` | `#2C1215` | Error banner |
| `--error-border` | `#F87171` | Invalid border |
| `--error-text` | `#FCA5A5` | Error copy |
| `--ok-text` | `#34D399` | Mass-balance closed badge |

---

## 3. Typography Scale
- **UI Sans**: `"Inter", "Segoe UI", system-ui, -apple-system, sans-serif`
- **Monospace / Numeric**: `"JetBrains Mono", "Cascadia Code", "Consolas", monospace`
- `h1` Page Title: `20px / 1.25`, weight `600`, tracking `-0.015em`
- `h2` Section / Card Title: `14px / 1.3`, weight `600`
- `h3` Group Header: `11px / 1.2`, weight `600`, uppercase, tracking `0.06em`, `--text-muted`
- Body / Control Label: `13px / 1.45`, weight `500`
- Metric Value: `22px / 1.15`, weight `600`, `tabular-nums`
- Metric Label / Unit: `11.5px / 1.3`, `--text-muted`
- Equation Display: `14.5px / 1.7` MathML + structured equation cards

---

## 4. Spacing Scale & Layout Grid
- Base unit: `4px`. Standard rhythm: `8px`, `12px`, `16px`, `20px`, `24px`.
- **Shell**:
  - Top bar: `52px` fixed height (`position: sticky; top: 0`)
  - Left rail: `248px` width on desktop (`>= 1024px`), collapsible drawer on `< 1024px`
  - Main content padding: `20px 24px`
- **Machine Page Grid**:
  - Left Input Column: `360px` (`340px` on `1024–1280px`) with sticky/scrollable parameter groups (`Feed`, `Machine`, `Operating`)
  - Right Simulation Canvas: `1fr`, minimum width `0` (prevents Plotly overflow)
    1. KPI Metric Strip (`grid-template-columns: repeat(auto-fit, minmax(150px, 1fr))`)
    2. Compact Labelled SVG Flow Schematic (`height: 156px`) + Live Stream Summary
    3. Tabbed Workspace (`Charts` | `Data Table` | `Theory & Equations`)

---

## 5. Components
- **Parameter Row**: Label + plain-language `?` tooltip trigger + unit badge on top line; paired range slider (`flex: 1`) and numeric input (`width: 82px`) on bottom line; inline range/error hint below when triggered.
- **Metric Card**: 1px bordered surface, compact label + unit, large `tabular-nums` value, optional comparison delta (`Δ vs saved baseline`).
- **Scenario Bar**: Preset selector, `Save Baseline` (stores current inputs & outputs in memory for live comparison), `Compare` toggle (overlays dashed baseline curves on charts and shows metric deltas), `Reset`, `Export CSV`, `Export PNG`.
- **Status & Feedback States**:
  - Loading indicator during API request (subtle spinner on top bar + disabled stale badge)
  - Inline error state if backend returns HTTP 422/400 (clear reason shown without wiping user inputs)
  - Advisory warning bar listing any inputs outside the book's recommended valid range.

---

## 6. Chart Style (Offline Plotly.js)
- **Colour-blind-safe Okabe–Ito Palette**:
  1. `#0072B2` (Deep Blue — primary product / actual curve)
  2. `#D55E00` (Vermilion — secondary / refuse / tailings / operating point)
  3. `#009E73` (Bluish Green — feed / corrected / ideal curve)
  4. `#E69F00` (Amber — middlings / reference curve)
  5. `#CC79A7` (Muted Rose — 5th series)
  6. `#56B4E9` (Sky Blue — 6th series)
- **Comparison Overlay**: Saved baseline curves render in muted slate (`#64748B` light / `#94A3B8` dark) with `dash: "dot"`.
- **Axes & Legends**: Explicit axis titles with units in brackets (e.g. `Particle Size [mm]`, `Cumulative Passing [%]`), subtle 1px gridlines, horizontal legend above plot area, unified hover mode (`hovermode: "x unified"`), transparent paper/plot background matching theme tokens.
