# Mineral Processing Unit Simulators (`ModSim Lab`)

Offline-capable mineral processing unit operation simulators implemented strictly from **R.P. King, *Modeling and Simulation of Mineral Processing Systems* (2nd edition, SME, 2012)**.

## Features
- **8 unit operation simulators** organized by Comminution, Classification, and Separation:
  1. **Jaw Crusher** (Section 5.6.1) — Product size distribution model
  2. **Ball Mill** (Sections 5.7.2–5.7.3) — Critical speed & Morrell/Austin power draw model
  3. **Hydrocyclone** (Sections 4.6.2–4.6.3) — Plitt model with partition curve & short-circuiting
  4. **Continuous Jig** (Sections 7.3.1–7.3.4) — King's multicomponent stratification model (1-stage & 2-stage)
  5. **Shaking Table** (Sections 7.2 & 7.4) — Gottfried–Jacobsen generalized partition function (coal data)
  6. **Drum Magnetic Separator** (Sections 8.5.1–8.5.2) — Hopstock force-balance & capacity model
  7. **WHIMS** (Section 8.6) — Dobby & Finch empirical capture model
  8. **Froth Flotation** (Section 9.8) — Simplified kinetic & Pogorely bubble-loading model
- **FastAPI + Custom HTML/CSS/JS Frontend**: Live parameter sliders + numeric boxes, plain-language tooltips, presets, baseline comparison, inline validation, range warnings, labelled SVG flow schematics, CSV/PNG export, Light/Dark themes, and **100% offline local Plotly.js**.

---

## Setup (Virtual Environment)

```powershell
# 1. Create and activate virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install pinned dependencies
pip install -r requirements.txt
```

*(Note: `static/vendor/plotly.min.js` is already bundled locally from the `plotly` package for offline execution.)*

---

## Run Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

---

## Launch the Application (One Command)

```powershell
.\.venv\Scripts\python.exe run.py
```

Or directly via Uvicorn:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Then open **http://127.0.0.1:8000** in your browser.
