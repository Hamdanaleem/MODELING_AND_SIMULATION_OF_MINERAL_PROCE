# Model Equations, Assumptions, and Sources

All models are taken directly from **R.P. King, *Modeling and Simulation of Mineral Processing Systems*, 2nd ed. (2012)**. All PDF page numbers refer to `MODELING_AND_SIMULATION_OF_MINERAL_PROCE (1).pdf` (note: printed pages 202–252 are absent from this PDF copy after PDF p. 205).

---

## 1. Jaw Crusher (`models/jaw_crusher.py`)
- **Source:** Section 5.6.1 *Jaw and Gyratory Crushers*, PDF pp. 185–187 (printed pp. 181–183), Eq. (5.35)–(5.40), Table 5.3.
- **Equations:**
  - $\text{throw} = \text{OSS} - \text{CSS}$, $r_i = D_i / \text{OSS}$
  - $K_U = [\ln(1 / (1 - P_T))]^{-0.67}$
  - $P_b = 1 - \exp(-(0.5 / K_U)^{1.5})$, $K_L = 0.5 [\ln(1 / (1 - P_b))]^{-1.18}$
  - $P(D_i) = 1 - \exp(-(r_i / K_U)^{1.5})$ for $r_i > 0.5$; $1 - \exp(-(r_i / K_L)^{0.85})$ for $r_i \le 0.5$
  - Optional gyratory alternative (Eq. 5.40): $P(D_i) = (r_i / 1.25)^{0.843}$ for $r_i \le 1.25$
- **Assumptions & Limitations:**
  - Product PSD is independent of feed PSD; valid only when $\text{OSS} < d_{50,\text{feed}}$ (p. 187).
  - Derived from single-manufacturer data; typical jaw reduction ratio is 4:1–9:1 and maximum feed size is ~80% of gape.

---

## 2. Ball Mill (`models/ball_mill.py`)
- **Source:** Sections 5.7.2–5.7.3 *Critical Speed & Power Drawn by Ball, SAG, and AG Mills*, PDF pp. 198–205 (printed pp. 194–201), Eq. (5.60)–(5.75).
- **Equations:**
  - $N_c = \frac{1}{2\pi}\sqrt{\frac{2g}{D_m}}$ [rev/s] $= \frac{42.3}{\sqrt{D_m}}$ [rpm]
  - $V_m = \frac{\pi}{4} D_m^2 L \left(1 + \frac{2(L_c - L)}{L}\frac{1 - (D_t/D_m)^3}{1 - D_t/D_m}\right)$
  - $V_B = J_b(1 - E)V_m$, $V_S = J_t U E V_m$, $V_{\text{Med}} = (J_t - J_b)(1 - E)V_m$
  - $\rho_c = \frac{V_B \rho_b + V_{\text{Med}}\rho_m + V_S(1-\phi_v)\cdot 1000 + V_S \phi_v \rho_S}{J_t V_m}$
  - Effective length $L_e$: Morrell Eq. (5.73) $L(1 + f_3)$ or Austin Eq. (5.72) $L(1 + 2.28 J_t(1-J_t)L_d/L)$
  - $\omega = 2(2.986\phi_c - 2.213\phi_c^2 - 0.4927)$, $\alpha = \frac{J_t(\omega - J_t)}{\omega^2}$
  - $\phi_{\max} = 0.954 - 0.135 J_t$, $\delta = \phi_c(1 - [1 - \phi_{\max}]\exp[-19.42(\phi_{\max} - \phi_c)])$
  - $P_{\text{net}} = K D_m^{2.5} L_e \rho_c \alpha \delta$ [W] ($K=7.98$ overflow, $9.10$ grate, $9.32$ overflow SAG)
  - $P_{\text{no-load}} = 1.68 D_m^{2.05} [\phi_c(0.667 L_d + L)]^{0.82}$ [kW]
- **Assumptions & Limitations:**
  - Predicts mechanical power draft only (not product grinding size distribution).
  - Morrell Eq. (5.73) is undefined at $J_t \ge 0.50$; falls back to Austin Eq. (5.72) above $J_t = 0.495$.

---

## 3. Hydrocyclone (`models/hydrocyclone.py`)
- **Source:** Sections 4.6.2–4.6.3 *Empirical Performance & Plitt Model*, PDF pp. 143–156 (printed pp. 138–151), Eq. (4.146)–(4.172); cross-checked with Ch. 10 Example 10.2 (PDF pp. 386–389).
- **Equations:**
  - $S = \text{cal}_S \frac{3.79 (D_u/D_o)^{3.31} (D_u^2 + D_o^2)^{0.36} h^{0.54} \exp(0.54\phi)}{D_c^{1.11} H^{0.24}}$, $R_v = \frac{S}{S+1}$
  - $d_{50c} = \text{cal}_{d50} \frac{2.69 \times 10^3 D_c^{0.46} D_i^{0.6} D_o^{1.21} \exp(6.3\phi)}{D_u^{0.71} h^{0.38} Q^{0.45} (\rho_s - \rho_f)^{0.5}}$ [$\mu$m] (SI units: m, m$^3$/s, kg/m$^3$, m head)
  - $\lambda_{\text{RR}} = \text{cal}_\lambda 2.96 (D_c^2 h / Q)^{0.15} \exp(-1.58 R_v)$, $SI = \exp(-1.572/\lambda_{\text{RR}})$
  - $e(d_p)$ via Rosin–Rammler (Eq. 4.149), Exponential sum (Eq. 4.150), or Logistic (Eq. 4.151)
  - $R_f = \alpha = \frac{R_v - \phi \sum_i e(d_{pi}) p_i^F}{1 - \phi \sum_i e(d_{pi}) p_i^F}$, $c(d_{pi}) = \alpha + (1 - \alpha) e(d_{pi})$
- **Assumptions & Limitations:**
  - Single-mineral density feed with free spigot discharge; underflow > ~76 wt% solids risks spigot roping (Sec. 4.7).
  - Flow-split correlation $S$ carries the largest empirical uncertainty and commonly requires plant calibration factors.

---

## 4. Continuous Jig (`models/jig.py`)
- **Source:** Sections 7.3.1–7.3.4 *Quantitative Stratification & Continuous Jigs*, PDF pp. 240–255 (printed pp. 287–302), Eq. (7.24)–(7.52), Table 7.3.
- **Equations:**
  - $\frac{dC_i(h)}{dh} = -\alpha C_i(h)(\rho_i - \bar{\rho}(h))$, $\bar{\rho}(h) = \sum_i C_i(h)\rho_i$, $\sum_i C_i(h) = 1$
  - $v(h) = \kappa h + (1 - \kappa) h^2$ (Eq. 7.48)
  - Iterative closure Eq. (7.46)–(7.47) & (7.38); splitter mixing zone $h_s \pm \delta$ for Yield $Y(h_s,\delta)$ and component recovery $R_i(h_s,\delta)$ (Eq. 7.49–7.51); Stage 2 feed $= C_i^p$ (Eq. 7.52).
- **Assumptions & Limitations:**
  - Assumes equilibrium stratification across monosize density classes with constant $\alpha$ per compartment.
  - Splitter turbulence modeled as a uniform mixing band of relative thickness $2\delta$.

---

## 5. Shaking Table (`models/shaking_table.py`)
- **Source:** Sections 7.2.2–7.2.4 & 7.4 *Generalized Partition Function Models*, PDF pp. 235–237 & 262–265 (printed pp. 282–284, 309–312), Eq. (7.6), (7.8), (7.53)–(7.55), Tables 7.1 & 7.5. **Coal data.**
- **Equations:**
  - $\frac{SG_s(d_{pi})}{\overline{SG}_s} = a + b \exp\left(-c \frac{d_{pi}}{\overline{d}_p}\right)$ with Table 7.5 shaking table values $a = 0.97, b = 0.30, c = 7.7$
  - $\text{EPM} = f_1 f_2 f_3 (\rho_{50} - 1)$, $I_c = \text{EPM}/\rho_{50}$
  - Corrected $R_c(\rho / SG_s)$ from Table 7.1 (Types 1, 2, 3, 4, 7, 8); actual $R(x) = \beta + (1 - \alpha - \beta) R_c(x)$.
- **Assumptions & Limitations:**
  - **Empirical coefficients ($a, b, c$, and $E_s = \rho_{50} - 1$) are strictly from fine coal washing tests.**
  - Assumes target composite cut SG $> 1.05$ and constant short-circuit fractions across particle sizes.

---

## 6. Drum Magnetic Separator (`models/drum_magnetic.py`)
- **Source:** Sections 8.5.1–8.5.2 *Hopstock Model for Dry Low-Intensity Magnetic Separator*, PDF pp. 284–288 (printed pp. 331–335), Eq. (8.25)–(8.29), (8.37)–(8.50).
- **Equations:**
  - $H^2(r) = H_0^2 \exp\left(-\frac{2\pi(r - R)}{\phi_0 R}\right)$, $f_m = \frac{2\pi\mu_0 H_0^2}{\phi_0 R}$, $V_m = \frac{0.5 v_p \kappa}{1 + \kappa N}$ ($\kappa = \rho_p \chi$)
  - $\omega_{\text{crit}} = \left(\frac{2\pi V_m \mu_0}{\phi_0 \rho_p v_p}\right)^{1/2} \frac{H_0}{R}$
  - $\sin\phi_d = \frac{V_m f_m}{\rho_p v_p g} - \frac{\omega^2 R}{g}$; integrated over distributed $p(f_m)$ across bed depth and mineral grade classes (Eq. 8.48)
  - $\text{Tonnage} = \omega R \rho_b b W$ (Eq. 8.49)
- **Assumptions & Limitations:**
  - Predicts size-independent separation (valid ~1–6 mm); dry separators are practically limited to $> 75\,\mu\text{m}$ (Sec. 8.4).
  - Eq. (8.48) field/bed dispersion uses a lognormal spread parameter `field_spread_cv` plus exponential field decay across `bed_depth_mm`.

---

## 7. WHIMS (`models/whims.py`)
- **Source:** Section 8.6 *Wet High-Intensity Magnetic Separation*, PDF pp. 288–290 (printed pp. 335–337), Eq. (8.51)–(8.54).
- **Equations:**
  - $G = \min(H, H_s)$, $M_L = \frac{H G (\rho \chi)^\beta d_p^{1.1}}{u^{1.3} L_m^{1.1}}$
  - $R_M = 0.5 + B \log_{10}(M_L / M_{50})$ clamped to $[0.05, 0.95]$
  - Total yield $Y$ includes physical entrapment $R_p$ (Eq. 8.54).
- **Assumptions & Limitations:**
  - King (p. 289) lists two Dobby–Finch parameter sets ($\beta=3.9, B=0.413, M_{50}=1.062\times 10^{-4}$ for $6.3\times 10^{-3} \le \varkappa \le 1.0\times 10^{-2}$, and $\beta=1.8, B=0.383, M_{50}=2.63\times 10^{-2}$) without explicit unit conversion constants; here $H, G$ are in T, $\varkappa$ is dimensionless SI, $d_p$ in $\mu\text{m}$, and $u$ in m/s (for $\beta=3.9$) or cm/s (for $\beta=1.8$).

---

## 8. Froth Flotation (`models/flotation.py`)
- **Source:** Section 9.8 *Simplified Kinetic Models for Flotation*, PDF pp. 349–359 (printed pp. 397–407), Eq. (9.113)–(9.133).
- **Equations:**
  - $\Phi_j(d_{pi}) = 2.33 \left(\frac{\varepsilon}{d_{pi}^2}\right)^{1/2} \exp\left(-\frac{\varepsilon}{d_{pi}^2}\right)\left(1 - \left(\frac{d_{pi}}{d_{p\max}}\right)^{1.5}\right)$, $\varepsilon = 0.5 d_{pm}^2$
  - $S_{av} = \frac{S_v V_c}{M \tau_b \bar{k}} \left(1 - \exp\left(-\frac{M \tau_b \bar{k}}{V_c}\right)\right)$, $S_v = \frac{6 Q_a \tau_b}{V_c D_b}$
  - $W^T p_{ij}^T = \frac{W^F p_{ij}^F}{1 + \gamma_{ij} k_j \Phi_j(d_{pi}) S_{av} \theta_T}$, $\theta_T = \frac{V_p}{Q^T}$, water balance $Q_w^C = \frac{1 - s^C}{\rho_w s^C} W^C$.
- **Assumptions & Limitations:**
  - Single perfectly mixed pulp cell with specified concentrate solids % $s^C$ and constant froth transmission $\gamma$.
  - Models true flotation kinetics; mechanical entrainment of ultra-fine gangue is not separately modeled.
