# Implementation Plan — Mineral Processing Machine Simulators

**Source Reference:** R.P. King, *Modeling and Simulation of Mineral Processing Systems*, 2nd Edition (SME, 2012). All PDF page numbers below refer to the project PDF (`MODELING_AND_SIMULATION_OF_MINERAL_PROCE (1).pdf`), which omits printed pages 202–252 (after PDF page 205).

---

## 1. Project Folder Structure

```text
c:\Arslan\
├── app.py                     # FastAPI application entrypoint + static serving (one command: `uvicorn app:app`)
├── run.py                     # Convenience launcher (`python run.py`) starting uvicorn on 127.0.0.1:8000
├── requirements.txt           # Pinned Python dependencies exported from .venv
├── IMPLEMENTATION_PLAN.md     # This architecture & model specification
├── PROGRESS.md                # Sequential per-machine implementation & test tracker
├── DESIGN.md                  # UI/UX design system (tokens, typography, layout, chart conventions)
├── MODELS.md                  # Detailed equations, assumptions, limitations, and book citations
├── README.md                  # Setup, virtual environment, test, and run instructions
├── models/
│   ├── __init__.py            # Registry & shared validation helpers
│   ├── common.py              # Shared size-class interpolation, P80/P50 helpers, mass-balance checks
│   ├── jaw_crusher.py         # 1. Jaw Crusher (Sec. 5.6.1, PDF pp. 185–187)
│   ├── ball_mill.py           # 2. Ball Mill Power Draw (Sec. 5.7.2–5.7.3, PDF pp. 198–205)
│   ├── hydrocyclone.py        # 3. Hydrocyclone Plitt Model (Sec. 4.6.2–4.6.3, PDF pp. 143–156)
│   ├── jig.py                 # 4. Continuous Jig Stratification Model (Sec. 7.3.1–7.3.4, PDF pp. 240–255)
│   ├── shaking_table.py       # 5. Shaking Table Generalized Partition (Sec. 7.2/7.4, PDF pp. 235–237, 262–265)
│   ├── drum_magnetic.py       # 6. Drum Magnetic Separator Hopstock Model (Sec. 8.5.1–8.5.2, PDF pp. 284–288)
│   ├── whims.py               # 7. WHIMS Dobby & Finch Model (Sec. 8.6, PDF pp. 288–290)
│   └── flotation.py           # 8. Froth Flotation Simplified Kinetic Model (Sec. 9.8, PDF pp. 349–359)
├── tests/
│   ├── test_jaw_crusher.py
│   ├── test_ball_mill.py
│   ├── test_hydrocyclone.py
│   ├── test_jig.py
│   ├── test_shaking_table.py
│   ├── test_drum_magnetic.py
│   ├── test_whims.py
│   ├── test_flotation.py
│   └── test_api.py            # FastAPI integration tests for all 8 endpoints + validation + presets
└── static/
    ├── index.html             # Single-page shell (overview + dynamic machine workspace)
    ├── css/
    │   └── styles.css         # Light/dark theme tokens, layout, components, responsive rules
    ├── js/
    │   ├── api.js             # Fetch wrapper, error/loading states
    │   ├── schemas.js         # Machine metadata, tooltips, presets, theory LaTeX/HTML, SVG schematic specs
    │   ├── charts.js          # Plotly wrapper (colour-blind-safe palette, theme sync, PNG export)
    │   ├── components.js      # Slider+input sync, metric cards, scenario compare, CSV export, data table
    │   └── app.js             # Router, overview page, machine page controller
    └── vendor/
        └── plotly.min.js      # Local copy from installed plotly package for 100% offline use
```

---

## 2. Libraries & Environment

- **Virtual Environment:** `.venv` (Python 3.15)
- **Installed Libraries (pinned in `requirements.txt`):**
  - `numpy`, `scipy`, `pandas`, `matplotlib` — numerical arrays, ODE/quadrature/root-finding, tabular data, verification plotting
  - `pymupdf` — PDF inspection & page rendering
  - `fastapi`, `uvicorn`, `httpx` — backend API & ASGI server
  - `plotly` — provides offline `plotly.min.js` bundle
  - `pytest` — automated model & API test suite

---

## 3. Machine Models Specification (Strictly From R.P. King, 2nd Ed.)

### Machine 1: Jaw Crusher (`models/jaw_crusher.py`)
- **Book Section & Source PDF Pages:** Section 5.6.1 *Jaw and Gyratory Crushers* — PDF pp. 185–187 (printed pp. 181–183).
- **Model:** Empirical Rosin–Rammler product size distribution model parameterized by Open-Side Setting ($\text{OSS}$) and material product type ($P_T$, Table 5.3).
- **Equations:**
  - $\text{throw} = \text{OSS} - \text{CSS}$
  - $D_{\max,\text{feed}} \approx 0.8 \times \text{Gape}$
  - $r_i = \frac{D_i}{\text{OSS}}$ (Eq. 5.35)
  - $K_U = \left[\ln\left(\frac{1}{1 - P_T}\right)\right]^{-0.67}$ (Eq. 5.36)
  - $P_b = 1 - \exp\left[-\left(\frac{0.5}{K_U}\right)^{1.5}\right]$ (Eq. 5.38)
  - $K_L = 0.5 \left[\ln\left(\frac{1}{1 - P_b}\right)\right]^{-1.18}$ (Eq. 5.37)
  - $P(D_i) = \begin{cases} 1 - \exp\left[-\left(\frac{r_i}{K_U}\right)^{1.5}\right], & r_i > 0.5 \\ 1 - \exp\left[-\left(\frac{r_i}{K_L}\right)^{0.85}\right], & r_i \le 0.5 \end{cases}$ (Eq. 5.39)
  - Optional reference curve (gyratory normalized logarithmic, Eq. 5.40): $P_{\log}(D_i) = \min\left(1, \left(\frac{r_i}{1.25}\right)^{0.843}\right)$
- **Inputs (units, defaults, valid ranges):**
  - `gape_mm`: Crusher gape [mm], default `900`, valid `200–2000`
  - `oss_mm`: Open-side setting $\text{OSS}$ [mm], default `120`, valid `25–400`
  - `css_mm`: Closed-side setting $\text{CSS}$ [mm], default `95`, valid `15–350` ($\text{CSS} < \text{OSS}$)
  - `feed_f80_mm`: Feed 80% passing size $F_{80}$ [mm], default `550`, valid `50–1600` (warn if $F_{80} > 0.8 \cdot \text{gape}$)
  - `feed_d50_mm`: Feed median size $d_{50}$ [mm], default `320`, valid `20–1200` (warn if $\text{OSS} \ge d_{50}$ per p. 187)
  - `material_type`: Material class from Table 5.3 (`soft_90`, `soft_spongy_85`, `average_90`, `average_spongy_85`, `hard_brittle_90`, `hard_tough_82`, `hard_slabby_75`), default `average_90` ($P_T = 0.90$)
  - `p_t_pct`: Product type $P_T$ [% passing $\text{OSS}$], default `90.0`, valid `50–98` (auto-updated by `material_type` or custom)
  - `throughput_tph`: Feed solids rate [t/h], default `450`, valid `10–4000`
- **Outputs:** $K_U$, $K_L$, $P_b$, $\text{throw}$ [mm], $P_{80}$ [mm], $P_{50}$ [mm], reduction ratio $F_{80}/P_{80}$ (warn outside 4:1–9:1), size-class cumulative passing $P(D_i)$ and retained mass fractions $p_i$.
- **Graphs:**
  1. Product & feed cumulative size distribution (% passing vs particle size [mm], log x-axis, with $\text{OSS}$ marker and Eq. 5.40 reference)
  2. Incremental size class mass distribution (retained % per size interval)

---

### Machine 2: Ball Mill (`models/ball_mill.py`)
- **Book Section & Source PDF Pages:** Sections 5.7.2–5.7.3 *Critical Speed of Rotation & Power Drawn by Ball, Semi-Autogenous, and Autogenous Mills* — PDF pp. 198–205 (printed pp. 194–201).
- **Model:** Morrell (1996) / Austin (1990) mill power draw model including cylindrical + conical end geometry, charge density, effective length, and no-load + net power.
- **Equations:**
  - $N_c = \frac{1}{2\pi}\left(\frac{2g}{D_m}\right)^{1/2} \text{ [rev/s]} = \frac{42.3}{D_m^{1/2}}\text{ [rev/min]}$ (Eq. 5.60–5.61); $N = \phi_c N_c$
  - $L_d = (L_c - L)/2$
  - $V_m = \frac{\pi}{4} D_m^2 L \left(1 + \frac{2(L_c - L)}{L}\frac{1 - (D_t/D_m)^3}{1 - D_t/D_m}\right)$ (Eq. 5.69; equals $\frac{\pi}{4}D_m^2 L$ when $L_c = L$)
  - $V_B = J_b(1 - E)V_m$, $V_S = J_t U E V_m$, $V_{\text{Med}} = (J_t - J_b)(1 - E)V_m$ (Eq. 5.70)
  - $\rho_c = \frac{V_B \rho_b + V_{\text{Med}} \rho_m + V_S(1 - \phi_v)\cdot 1000 + V_S \phi_v \rho_s}{J_t V_m}$ (Eq. 5.71)
  - Effective length: Morrell Eq. (5.73) $L_e = L(1 + f_3)$ with $f_3 = \frac{0.092}{J_t(1-1.03J_t)}\frac{L_d}{L(1 - D_t/D_m)}\left[\left(\frac{0.625}{0.5-J_t}\right)^{0.1} - \left(\frac{0.625}{0.5-J_t}\right)^4\right]$ (or Austin Eq. 5.72 $L_e = L(1 + 2.28 J_t(1-J_t)L_d/L)$ when selectable or $J_t \ge 0.48$)
  - $\omega = 2(2.986 \phi_c - 2.213 \phi_c^2 - 0.4927)$, $\alpha = \frac{J_t(\omega - J_t)}{\omega^2}$ (Eq. 5.74)
  - $\phi_{\max} = 0.954 - 0.135 J_t$, $\delta = \phi_c(1 - [1 - \phi_{\max}]\exp[-19.42(\phi_{\max} - \phi_c)])$ (Eq. 5.75)
  - $P_{\text{net}} = K D_m^{2.5} L_e \rho_c \alpha \delta / 1000\text{ [kW]}$ (Eq. 5.67, $K=7.98$ overflow, $K=9.10$ grate, $K=9.32$ overflow SAG)
  - $P_{\text{noload}} = 1.68 D_m^{2.05} [\phi_c(0.667 L_d + L)]^{0.82}\text{ [kW]}$ (Eq. 5.68)
  - $P_{\text{gross}} = P_{\text{noload}} + P_{\text{net}}\text{ [kW]}$ (Eq. 5.66)
- **Inputs (units, defaults, valid ranges):**
  - `diameter_m` ($D_m$): Inside-liner mill diameter [m], default `3.51` (Table 10.3), valid `0.5–12.0`
  - `belly_length_m` ($L$): Cylindrical belly length [m], default `4.11`, valid `0.5–15.0`
  - `centerline_length_m` ($L_c$): Center-line length [m], default `4.11`, valid `0.5–18.0` ($L_c \ge L$)
  - `trunnion_diameter_m` ($D_t$): Trunnion diameter [m], default `0.90`, valid `0.1–4.0` ($D_t < D_m$)
  - `discharge_type`: `overflow` ($K=7.98$), `grate` ($K=9.10$), `sag_overflow` ($K=9.32$), default `overflow`
  - `fraction_critical_speed` ($\phi_c$): Mill speed fraction of critical [-], default `0.75`, valid `0.40–0.98` (typical 0.65–0.82)
  - `total_charge_filling` ($J_t$): Total charge volumetric filling [-], default `0.35`, valid `0.10–0.49`
  - `ball_filling` ($J_b$): Steel ball volumetric filling [-], default `0.35`, valid `0.00–0.49` ($J_b \le J_t$)
  - `voidage` ($E$): Media bed voidage [-], default `0.40`, valid `0.25–0.50`
  - `void_slurry_fill` ($U$): Fraction of voidage filled with slurry [-], default `1.00`, valid `0.0–1.2`
  - `slurry_solids_vol_frac` ($\phi_v$): Volume fraction solids in slurry [-], default `0.45`, valid `0.0–0.70`
  - `ball_density_kg_m3` ($\rho_b$): Ball density [kg/m$^3$], default `7800`, valid `6000–8500`
  - `ore_density_kg_m3` ($\rho_s$, $\rho_m$): Solids/ore density [kg/m$^3$], default `2700`, valid `1200–6000`
  - `effective_length_model`: `morrell` (Eq. 5.73) or `austin` (Eq. 5.72), default `morrell`
- **Outputs:** Critical speed $N_c$ [rpm], operating speed $N$ [rpm], $V_m$ [m$^3$], $L_e$ [m], $\rho_c$ [kg/m$^3$], $\alpha$, $\delta$, net power [kW], no-load power [kW], gross power [kW], power draw per unit volume [kW/m$^3$], charge mass [t].
- **Graphs:**
  1. Power draw vs. mill speed ($\phi_c = 0.50\text{–}1.00$) showing net, no-load, and gross power + operating point (reproducing Fig. 5.23 shape)
  2. Power draw vs. total charge filling ($J_t = 0.10\text{–}0.49$) at current speed

---

### Machine 3: Hydrocyclone (`models/hydrocyclone.py`)
- **Book Section & Source PDF Pages:** Sections 4.6.2–4.6.3 *Empirical Performance Models & Plitt Model for the Hydrocyclone* — PDF pp. 143–156 (printed pp. 138–151; verified with Ch. 10 Example 10.2 PDF pp. 386–389).
- **Model:** Plitt (1976) empirical model in SI units with Rosin–Rammler (or Logistic / Exponential-sum) corrected classification function, short-circuit bypass $\alpha = R_f$, and iterative closure on $R_f$.
- **Equations:**
  - $S = \text{cal}_S \cdot \frac{3.79 (D_u/D_o)^{3.31} (D_u^2 + D_o^2)^{0.36} h^{0.54} \exp(0.54\phi)}{D_c^{1.11} H^{0.24}}$ (Eq. 4.161)
  - $R_v = \frac{S}{S + 1}$ (Eq. 4.162)
  - $d_{50c} = \text{cal}_{d50} \cdot \frac{2.69 \times 10^3 D_c^{0.46} D_i^{0.6} D_o^{1.21} \exp(6.3\phi)}{D_u^{0.71} h^{0.38} Q_{\text{unit}}^{0.45} (\rho_s - \rho_f)^{0.5}}$ [$\mu$m] (Eq. 4.168)
  - $\lambda_{\text{RR}} = \text{cal}_{\lambda} \cdot 2.96 \left(\frac{D_c^2 h}{Q_{\text{unit}}}\right)^{0.15} \exp(-1.58 R_v)$ (Eq. 4.169); $SI = \exp(-1.572 / \lambda_{\text{RR}})$ (Eq. 4.154, 4.170)
  - Ideal/corrected classification $e(d_p)$ (Eq. 4.149–4.151): Rosin–Rammler $1 - \exp(-0.693 (d_p/d_{50c})^\lambda)$, Exponential sum, or Logistic
  - $R_f = \alpha = \frac{R_v - \phi \sum_i e(d_{pi}) p_i^F}{1 - \phi \sum_i e(d_{pi}) p_i^F}$ (Eq. 4.167), $R_s = \sum_i c(d_{pi}) p_i^F$ (Eq. 4.165), $c(d_{pi}) = \alpha + (1 - \alpha) e(d_{pi})$ (Eq. 4.146)
  - $p_i^O = \frac{(1 - c(d_{pi})) p_i^F}{1 - R_s}$ (Eq. 4.171), $p_i^U = \frac{c(d_{pi}) p_i^F}{R_s}$ (Eq. 4.172)
- **Inputs (units, defaults, valid ranges):**
  - `cyclone_diameter_m` ($D_c$): Cyclone diameter [m], default `0.38` (Table 10.2), valid `0.05–1.50`
  - `inlet_diameter_m` ($D_i$): Inlet diameter [m], default `0.10`, valid `0.01–0.50`
  - `vortex_finder_m` ($D_o$): Vortex finder diameter [m], default `0.152`, valid `0.015–0.65`
  - `spigot_diameter_m` ($D_u$): Spigot/apex diameter [m], default `0.076`, valid `0.008–0.45` ($D_u < D_o$)
  - `vortex_spigot_dist_m` ($h$): Vortex finder to spigot distance [m], default `1.281`, valid `0.10–4.0`
  - `feed_head_m` ($H$): Slurry feed head [m], default `3.81`, valid `1.0–40.0`
  - `n_cyclones`: Number of parallel cyclones in cluster [-], default `3`, valid `1–20`
  - `solids_feed_tph`: Total solids feed rate [t/h], default `418.0`, valid `1–5000`
  - `feed_solids_wt_pct`: Feed solids mass fraction [%], default `66.9`, valid `5–75`
  - `solids_density_kg_m3` ($\rho_s$): Solids density [kg/m$^3$], default `2700`, valid `1200–7500`
  - `fluid_density_kg_m3` ($\rho_f$): Fluid density [kg/m$^3$], default `1000`, valid `800–1500`
  - `feed_d50_um`: Feed median size (Rosin–Rammler feed curve) [$\mu$m], default `220`, valid `10–2000`
  - `feed_slope`: Feed Rosin–Rammler exponent [-], default `1.25`, valid `0.4–3.5`
  - `partition_type`: `rosin_rammler`, `exponential_sum`, `logistic`, default `rosin_rammler`
  - `cal_flow_split`, `cal_d50`, `cal_sharpness`: Calibration multipliers [-], defaults `1.0, 1.0, 1.0` (preset for Ex 10.2: `2.0, 1.0, 0.362`)
- **Outputs:** $S$, $R_v$, $R_f$ (bypass $\alpha$), $R_s$ (solids recovery to underflow), $d_{50c}$ [$\mu$m], $d_{50}$ [$\mu$m], $\lambda$, $SI$, underflow & overflow solids/water flowrates [t/h], % solids, $P_{80}$ overflow/underflow [$\mu$m]. Warn if underflow % solids > 75% (roping risk, Sec. 4.7) or $R_f \le 0$.
- **Graphs:**
  1. Actual $c(d_p)$ and corrected $e(d_p)$ partition curves (recovery to underflow vs particle size [$\mu$m], log x-axis, with $d_{50c}$, $d_{50}$, $\alpha$ annotated)
  2. Feed, overflow, and underflow cumulative size distributions (% passing vs particle size [$\mu$m])

---

### Machine 4: Continuous Jig (`models/jig.py`)
- **Book Section & Source PDF Pages:** Sections 7.3.1–7.3.4 *Quantitative Model for Stratification & Performance of Continuously Operating Single- and Double-Stage Jigs* — PDF pp. 240–255 (printed pp. 287–302).
- **Model:** King's equilibrium potential-energy/Fickian-diffusion stratification model for multicomponent beds with longitudinal velocity profile $v(h)$ and splitter turbulent mixing zone $2\delta$ (supporting 1-stage and 2-stage continuous jigs).
- **Equations:**
  - $\frac{dC_i(h)}{dh} = -\alpha C_i(h)(\rho_i - \bar{\rho}(h))$, $\bar{\rho}(h) = \sum_{i=1}^n C_i(h)\rho_i$, $\sum_i C_i(h) = 1$ (Eq. 7.24–7.26)
  - Velocity profile: $v(h) = \kappa h + (1 - \kappa)h^2$ (Eq. 7.48)
  - Mass balance integral condition: $C_i^f = \frac{\int_0^1 C_i(h)v(h)\,dh}{\sum_j \int_0^1 C_j(h)v(h)\,dh}$ (Eq. 7.44)
  - Iterative update: $\beta C_i^0 = \frac{C_i^f}{\int_0^1 \exp\left[-\alpha\rho_i h + \alpha\int_0^h \bar{\rho}(u)\,du\right] v(h)\,dh}$ (Eq. 7.46), $C_i^0 = \frac{\beta C_i^0}{\sum_j \beta C_j^0}$ (Eq. 7.47), $C_i(h) = C_i^0 \exp\left[-\alpha\rho_i h + \alpha\int_0^h \bar{\rho}(u)\,du\right]$ (Eq. 7.38), normalized at each height $h$.
  - Yield & recovery to lighter product (Eq. 7.49–7.51):
    $Y(h_s, \delta) = \frac{\frac{1}{2}\int_{h_s-\delta}^{h_s+\delta} \bar{\rho}(h)v(h)\,dh + \int_{h_s+\delta}^1 \bar{\rho}(h)v(h)\,dh}{\int_0^1 \bar{\rho}(h)v(h)\,dh}$,
    $R_i(h_s, \delta) = \frac{\frac{1}{2}\int_{h_s-\delta}^{h_s+\delta} C_i(h)v(h)\,dh + \int_{h_s+\delta}^1 C_i(h)v(h)\,dh}{\int_0^1 C_i(h)v(h)\,dh}$
  - Double-stage jig: Stage 2 feed equals Stage 1 lighter product $C_i^p$ (Eq. 7.52) with Stage 2 parameters $\alpha_2, \kappa_2, h_{s2}, \delta_2$.
- **Inputs (units, defaults, valid ranges):**
  - `num_stages`: `1` (single-stage) or `2` (two-stage Baum/Batac), default `1`
  - `alpha_stage1` ($\alpha_1$): Specific stratification constant stage 1 [m$^3$/kg], default `0.03`, valid `0.001–0.20`
  - `cut_height_stage1` ($h_{s1}$): Relative cutter split height [-], default `0.56` (Table 7.3 Baum 1), valid `0.05–0.95`
  - `kappa_stage1` ($\kappa_1$): Velocity profile parameter [-], default `0.50`, valid `0.0–2.0`
  - `delta_stage1` ($\delta_1$): Splitter disturbance half-thickness [-], default `0.05`, valid `0.0–0.20`
  - `alpha_stage2`, `cut_height_stage2`, `kappa_stage2`, `delta_stage2`: Stage 2 parameters (active when `num_stages=2`; defaults `0.091, 0.39, 0.50, 0.05` from Table 7.3)
  - `feed_tph`: Solids feed rate [t/h], default `250`, valid `10–2000`
  - `density_preset`: Coal 9-class (Fig. 7.9: `1360–3100 kg/m³`), 4-component (Fig. 7.8: `1350, 1500, 1700, 2100 kg/m³`), or Binary (Fig. 7.7: `2670, 3300 kg/m³`), default `coal_9`
- **Outputs:** Mass yield to clean/light product [%], refuse yield [%], bed density at cutter $\bar{\rho}(h_s)$ [kg/m$^3$], recovery of each density component to lights/refuse, effective partition curve $R_i$ vs $\rho_i$, stage 2 middlings/clean/refuse breakdown when 2-stage.
- **Graphs:**
  1. Vertical equilibrium concentration profiles $C_i(h)$ vs relative bed height $h \in [0, 1]$ with $h_s$ and $\pm\delta$ band marked (reproducing Fig. 7.7/7.9)
  2. Average bed density profile $\bar{\rho}(h)$ & velocity profile $v(h)$ vs height $h$ + partition recovery by density class $\rho_i$

---

### Machine 5: Shaking Table (`models/shaking_table.py`)
- **Book Section & Source PDF Pages:** Sections 7.2.2–7.2.4 & 7.4 *Generalized Partition Function Models for Gravity Separation Units* — PDF pp. 235–237, 262–265 (printed pp. 282–284, 309–312). **Coal data.**
- **Model:** Gottfried–Jacobsen (1977) generalized partition function with Table 7.5 shaking table parameters ($a=0.97, b=0.30, c=7.7$), Osborne (1988) EPM correlation ($E_s = \rho_{50}-1$), Table 7.1 corrected partition function, and short-circuiting (Eq. 7.6).
- **Equations:**
  - $\frac{SG_s(d_{pi})}{\overline{SG}_s} = a + b \exp\left(-c \frac{d_{pi}}{\overline{d}_p}\right)$ (Eq. 7.53–7.54), with $a=0.97, b=0.30, c=7.7$ (Table 7.5, Shaking table)
  - $\text{EPM} = f_1 f_2 f_3 E_s$, $E_s = \rho_{50} - 1$ (Eq. 7.55, p. 312), $I_c = \frac{\text{EPM}}{\rho_{50}}$ (Eq. 7.8)
  - Corrected partition $R_c(x)$ where $x = \rho / SG_s(d_{pi})$ using Table 7.1 (e.g. Type 1 Normal $G[\lambda(1-x)]$, Type 3 Logistic $\frac{1}{1+\exp(\lambda(x-1))}$, Type 7 Exponential sum $\frac{e^\lambda - 1}{e^\lambda + e^{\lambda x} - 2}$, etc.)
  - Actual partition (recovery to floats/clean coal): $R(x) = \beta + (1 - \alpha - \beta) R_c(x)$ (Eq. 7.6), where $\alpha$ = short-circuit to sinks/refuse, $\beta$ = short-circuit to floats/clean coal
- **Inputs (units, defaults, valid ranges):**
  - `target_sg` ($\overline{SG}_s$): Target composite cut specific gravity [-], default `1.60`, valid `1.25–2.20`
  - `a_param`, `b_param`, `c_param`: Gottfried–Jacobsen constants (defaults `0.97, 0.30, 7.7` from Table 7.5)
  - `partition_model`: Table 7.1 model (`type_1`, `type_3`, `type_4`, `type_7`), default `type_3`
  - `f1_size_factor`, `f2_equip_factor`, `f3_guarantee`: Osborne EPM multipliers [-], defaults `1.0, 1.0, 1.15` (1.1–1.2 per p. 312)
  - `alpha_short_sinks` ($\alpha$): Short-circuit to sinks/refuse [-], default `0.02`, valid `0.0–0.25`
  - `beta_short_floats` ($\beta$): Short-circuit to floats/clean coal [-], default `0.02`, valid `0.0–0.25` ($\alpha+\beta < 1$)
  - `feed_tph`: Fine coal feed rate [t/h], default `12.0`, valid `1.0–50.0`
  - `coal_washability_preset`: Standard fine coal ($0.15\text{–}6.0\text{ mm}$, SG $1.30\text{–}2.40$, with ash %), low-ash coal, high-ash coal
- **Outputs:** Clean coal yield [%], refuse yield [%], clean coal ash [%], refuse ash [%], combustible recovery [%], composite actual $\rho_{50}$, composite $\text{EPM}$ and $I_c$, size-by-size $SG_s(d_{pi})$.
- **Graphs:**
  1. Size-fraction & composite partition curves (% recovery to clean coal/floats vs specific gravity)
  2. Size-dependent cut point shift $SG_s(d_p)$ vs particle size $d_p$ + coal washability yield–ash curve

---

### Machine 6: Drum Magnetic Separator (`models/drum_magnetic.py`)
- **Book Section & Source PDF Pages:** Sections 8.5.1–8.5.2 *Hopstock Model for the Dry Low-Intensity Magnetic Separator* — PDF pp. 284–288 (printed pp. 331–335, plus Eq. 8.25–8.29 on pp. 275–276).
- **Model:** Hopstock (1975) force-balance detachment model with distributed field intensity & particle magnetic volume integration (Eq. 8.37–8.50).
- **Equations:**
  - $H_r = H_0 \cos\left(\pi \frac{\phi}{\phi_0}\right)\exp\left(-\frac{\pi(r-R)}{\phi_0 R}\right)$, $H_\phi = H_0 \sin\left(\pi \frac{\phi}{\phi_0}\right)\exp\left(-\frac{\pi(r-R)}{\phi_0 R}\right)$, $H^2 = H_0^2 \exp\left(-\frac{2\pi(r-R)}{\phi_0 R}\right)$ (Eq. 8.37–8.39)
  - $f_m = \frac{2\pi \mu_0 H_0^2}{\phi_0 R}$ [N/m$^3$] (Eq. 8.42), $\kappa = \rho_p \chi$ (Eq. 8.25), $V_m = \frac{0.5 v_p \kappa}{1 + \kappa N}$ (Eq. 8.26)
  - $F_r = -V_m f_m$, $F_C = \rho_p v_p \omega^2 R$, $F_{Gr} = \rho_p v_p g \sin\phi$ (Eq. 8.41, 8.43–8.44)
  - $\omega_{\text{crit}} = \left(\frac{2\pi V_m \mu_0}{\phi_0 \rho_p v_p}\right)^{1/2} \frac{H_0}{R}$ (Eq. 8.46)
  - $\sin\phi_d = \frac{V_m f_m}{\rho_p v_p g} - \frac{\omega^2 R}{g}$ (Eq. 8.47)
  - Yield to tailing (Eq. 8.48) via distributed magnetic force density $p(f_m)$ and grade classes $g$ (reporting to Tailing $\phi_d < \phi_T$, Middling $\phi_T \le \phi_d < \phi_C$, Magnetics $\phi_d \ge \phi_C$)
  - Capacity: $\text{Tonnage} = \omega R \rho_b b W_{\text{drum}}$ [kg/s $\to$ t/h] (Eq. 8.49) and critical tonnage (Eq. 8.50)
- **Inputs (units, defaults, valid ranges):**
  - `drum_radius_m` ($R$): Drum radius [m], default `0.45`, valid `0.15–1.0`
  - `drum_width_m` ($W_d$): Drum width [m], default `1.5`, valid `0.3–3.5`
  - `drum_rpm`: Drum rotational speed [rpm], default `45`, valid `5–150`
  - `field_h0_ka_m` ($H_0$): Surface magnetic field strength [kA/m], default `120`, valid `20–400`
  - `pole_pitch_angle_deg` ($\phi_0$): Pole pitch angle [deg], default `30`, valid `10–60`
  - `tailing_splitter_deg` ($\phi_T$): Tailing splitter angle [deg], default `35`, valid `5–75`
  - `middling_splitter_deg` ($\phi_C$): Concentrate/middling splitter angle [deg], default `75`, valid `20–90` ($\phi_C > \phi_T$)
  - `bed_depth_mm` ($b$): Particle bed depth on drum [mm], default `4.0`, valid `0.5–15.0`
  - `bulk_density_kg_m3` ($\rho_b$): Bed bulk density [kg/m$^3$], default `2200`, valid `1000–3800`
  - `demag_factor` ($N$): Particle demagnetization factor [-], default `0.333`, valid `0.1–1.0`
  - `field_spread_cv`: Field-density spread coefficient of variation (for Eq. 8.48 dispersion) [-], default `0.20`, valid `0.01–0.50`
  - `ore_preset`: Magnetite–silica liberation distribution (or hematite–quartz / ilmenite–gangue)
- **Outputs:** Magnetics yield [%], middlings yield [%], tailings yield [%], magnetic mineral recovery [%], concentrate grade [%], critical speed $\omega_{\text{crit}}$ [rpm] for target grade, separator capacity [t/h], surface force density $f_m$ [kN/m$^3$].
- **Graphs:**
  1. Product split (Magnetics, Middlings, Tailings mass % & grade recovery) vs drum speed [rpm]
  2. Magnetic field $H(r)/H_0$ decay with radial distance $(r-R)$ & detachment angle $\phi_d$ vs mineral grade $g$

---

### Machine 7: WHIMS — Wet High-Intensity Magnetic Separator (`models/whims.py`)
- **Book Section & Source PDF Pages:** Section 8.6 *Wet High-Intensity Magnetic Separation* — PDF pp. 288–290 (printed pp. 335–337).
- **Model:** Dobby and Finch (1977) empirical capture probability model with saturation field gradient, matrix loading, and physical entrapment.
- **Equations:**
  - $G = H$ if $H < H_s$, else $G = H_s$
  - $M_L = \frac{H G (\rho \chi)^\beta d_p^{1.1}}{u^{1.3} L_m^{1.1}}$ (Eq. 8.52)
  - $R_M(\chi, d_p) = \begin{cases} 0.05, & M_L < M_{50} 10^{-0.45/B} \\ 0.5 + B \log_{10}\left(\frac{M_L}{M_{50}}\right), & M_{50} 10^{-0.45/B} \le M_L \le M_{50} 10^{0.45/B} \\ 0.95, & M_L > M_{50} 10^{0.45/B} \end{cases}$ (Eq. 8.53)
  - Total yield to magnetics (Eq. 8.54): $Y = \sum_i \sum_j R_m(\chi(g_i), d_{pj}) p_{ij}(g_i | d_{pj}) p_j(d_{pj}) + \sum_j R_p(d_{pj}) p_j(d_{pj})$ (total capture per class bounded in $[0, 1]$)
- **Unit Note (explicitly surfaced):** In Eq. (8.52), the book provides two calibrated parameter sets (`β=3.9, B=0.413, M50=1.062e-4` for $6.3\times 10^{-3} \le \varkappa \le 1.0\times 10^{-2}$, and `β=1.8, B=0.383, M50=2.63e-2`) without listing the scaling units of $H, d_p, u$. In our implementation, $H, H_s$ are in Tesla [T], $\varkappa = \rho\chi$ is dimensionless SI volumetric susceptibility, $d_p$ is in $\mu\text{m}$, and $u$ is in m/s for the $\beta=3.9$ regime (where $M_L \sim 10^{-4}$ matches $M_{50}=1.062\times 10^{-4}$), and we also support the $\beta=1.8$ regime with explicit user-selectable `M50` / calibration preset.
- **Inputs (units, defaults, valid ranges):**
  - `field_h_t` ($H$): Background magnetic induction [T], default `1.1`, valid `0.1–2.5`
  - `saturation_hs_t` ($H_s$): Matrix wire saturation [T], default `1.8`, valid `0.5–2.5`
  - `slurry_velocity_m_s` ($u$): Average slurry velocity through matrix [m/s], default `0.12`, valid `0.02–0.60`
  - `matrix_loading` ($L_m$): Matrix loading ratio [-], default `0.05`, valid `0.005–0.30`
  - `param_regime`: `dobby_high_kappa` ($\beta=3.9, B=0.413, M_{50}=1.062\times 10^{-4}$) or `dobby_general` ($\beta=1.8, B=0.383, M_{50}=2.63\times 10^{-2}$), default `dobby_high_kappa`
  - `entrapment_frac` ($R_p$): Physical entrapment baseline fraction [-], default `0.02`, valid `0.0–0.15`
  - `vol_susceptibility` ($\varkappa = \rho\chi$): Target paramagnetic mineral volumetric susceptibility [-], default `0.008`, valid `0.0005–0.05`
  - `feed_tph`: Solids feed rate [t/h], default `40`, valid `1–500`
- **Outputs:** Magnetics mass yield [%], target paramagnetic recovery [%], non-magnetic recovery [%], concentrate grade [%], $G$ [T], $M_L$ at $d_{50}$, recovery by particle size class.
- **Graphs:**
  1. Recovery $R_M$ vs particle size $d_p$ [$\mu$m] across magnetic field levels ($0.5\text{–}2.0\text{ T}$)
  2. Capture curve $R_M$ vs loading group $M_L$ (log x-axis showing 0.05/0.95 bounds and $M_{50}$)

---

### Machine 8: Froth Flotation (`models/flotation.py`)
- **Book Section & Source PDF Pages:** Section 9.8 *Simplified Kinetic Models for Flotation* (9.8, 9.8.1, 9.8.2, 9.8.3) — PDF pp. 349–359 (printed pp. 397–407).
- **Model:** Continuous well-mixed flotation cell kinetic model with particle-size recovery factor $\Phi_j(d_{pi})$, Pogorely average available bubble surface area $S_{av}$, froth transmission $\gamma_{ij}$, iterative cell residence time $\theta_T$ & water balance, plus batch time-recovery kinetics.
- **Equations:**
  - Size factor: $\Phi_j(d_{pi}) = 2.33 \left(\frac{\varepsilon}{d_{pi}^2}\right)^{1/2} \exp\left(-\frac{\varepsilon}{d_{pi}^2}\right)\left(1 - \left(\frac{d_{pi}}{d_{p\max}}\right)^{1.5}\right)$ for $d_{pi} < d_{p\max}$ else $0$, with $\varepsilon = 0.5 d_{pm}^2$ (Eq. 9.126, 9.128)
  - Bubble surface area per unit volume: $S_v = \frac{6 Q_a \tau_b}{V_c D_b}$
  - Pogorely available area: $S_{av} = \frac{S_v V_c}{M \tau_b \bar{k}}\left(1 - \exp\left(-\frac{M \tau_b \bar{k}}{V_c}\right)\right)$, $\bar{k} = \sum_{ij} k_j \Phi_j(d_{pi}) p_{ij}^T$ (Eq. 9.116–9.118)
  - Continuous cell balance (solved iteratively): $W^T p_{ij}^T = \frac{W^F p_{ij}^F}{1 + \gamma_{ij} k_j \Phi_j(d_{pi}) S_{av} \theta_T}$ (Eq. 9.125), $\theta_T = \frac{V_p}{Q^T}$ (Eq. 9.123), $Q^T = \sum_{ij}\frac{W^T p_{ij}^T}{\rho_{sj}} + Q_w^T$ (Eq. 9.124)
  - Water balance (Eq. 9.129–9.131): $Q_w^C = \frac{1 - s^C}{\rho_w s^C} W^C$, $Q_w^T = Q_w^F - Q_w^C$
  - Batch flotation curve (Eq. 9.114, 9.127): $R_{ij}(t) = \mathfrak{R}_{ij}(1 - \exp(-k_j S_{av} \Phi_j(d_{pi}) t))$
- **Inputs (units, defaults, valid ranges):**
  - `cell_volume_m3` ($V_c$): Flotation cell volume [m$^3$], default `10.0`, valid `0.5–300.0`
  - `pulp_volume_frac`: Pulp volume fraction of cell ($V_p/V_c$) [-], default `0.85`, valid `0.50–0.95`
  - `air_flow_m3_min` ($Q_a$): Aeration rate [m$^3$/min], default `12.0`, valid `0.5–150.0`
  - `bubble_diameter_mm` ($D_b$): Mean bubble diameter [mm], default `1.2`, valid `0.4–4.0`
  - `bubble_res_time_s` ($\tau_b$): Average bubble residence time in pulp [s], default `4.0`, valid `0.5–15.0`
  - `froth_transmission` ($\gamma$): Froth transmission coefficient [-], default `0.65`, valid `0.05–1.0`
  - `conc_solids_pct` ($s^C$): Concentrate solids content [%], default `30.0`, valid `5–60`
  - `feed_solids_tph` ($W^F$): Feed solids mass rate [t/h], default `100.0`, valid `1–2000`
  - `feed_solids_pct` ($s^F$): Feed pulp solids content [%], default `32.0`, valid `10–60`
  - `k_valuable` ($k_1$): Valuable mineral kinetic constant [m/s], default `0.0025`, valid `0.0001–0.05`
  - `k_gangue` ($k_2$): Gangue kinetic constant [m/s], default `0.00025`, valid `0.0–0.01`
  - `d_pm_um` ($d_{pm}$): Peak flotation particle size [$\mu$m], default `45.0`, valid `5–150`
  - `d_pmax_um` ($d_{p\max}$): Maximum floatable particle size [$\mu$m], default `220.0`, valid `50–800`
  - `non_floatable_val_pct`: Non-floatable fraction of valuable mineral [%], default `5.0`, valid `0–50`
  - `feed_valuable_grade_pct`: Feed valuable mineral grade [%], default `4.0`, valid `0.2–50`
- **Outputs:** Valuable recovery [%], gangue recovery [%], mass pull to concentrate [%], concentrate grade [%], tailings grade [%], enrichment ratio, residence time $\theta_T$ [min], $S_{av}$ [m$^{-1}$], water recovery to concentrate [%].
- **Graphs:**
  1. Recovery-by-size curve $R(d_p)$ for valuable mineral and gangue (reproducing Fig. 9.22 bell-shaped profile)
  2. Batch kinetic recovery vs time $t$ (0–16 min) + Grade–Recovery trade-off across residence time
