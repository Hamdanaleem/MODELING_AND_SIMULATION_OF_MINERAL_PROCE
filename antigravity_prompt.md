# Task: Mineral processing machine simulators in Python

## Source book
The project root contains a PDF: R.P. King, *Modeling and Simulation of Mineral Processing Systems*, 2nd ed. All page numbers below are **PDF page numbers**, not printed ones. This copy is missing printed pages 202–252 (after PDF page 205), so do not look for or invent content from them.

## How to work
1. First, inspect the project folder and read the relevant PDF pages. Render equation pages as images and read them visually, because text extraction garbles equations.
2. Write `IMPLEMENTATION_PLAN.md`: folder structure, libraries, and for each machine the chosen model, its equations, inputs with units, default values and valid ranges, outputs, graphs, and source PDF page.
3. After the plan, carry out all phases without stopping for further confirmation. Build one machine at a time: code it, test it, fix it, tick it off in `PROGRESS.md`, then start the next.
4. Create a virtual environment, install the libraries (numpy, scipy, matplotlib, pandas, pymupdf, pytest, fastapi, uvicorn, plotly, httpx), and pin versions in `requirements.txt`. Ask before installing anything system-wide.

## Machines and models (one model each)
All models must come from the book. Build only these 8 machines and do not add others or use outside models:
1. Jaw crusher: product size distribution model, section 5.6.1 (pp. 185–187)
2. Ball mill: mill power draw model (pp. 198–205)
3. Hydrocyclone: Plitt model with partition curve (pp. 143–156)
4. Jig (ball jig): King's stratification model for continuous jigs (about pp. 240–255)
5. Shaking table: generalized partition function with the shaking table parameters (about pp. 255–265). Note that these data are for coal.
6. Drum magnetic separator: Hopstock model (pp. 284–288)
7. WHIMS: Dobby and Finch model (pp. 288–290)
8. Froth flotation: a kinetic model from chapter 9 (from p. 294); pick the simplest complete one

## The application
- Python does all calculations. A FastAPI backend exposes the models, and a custom HTML, CSS and JavaScript front end displays them (no Streamlit, no Node build step).
- Serve Plotly.js and all other assets locally so the app works offline.
- Keep each model in its own file under `models/`, separate from the API and UI code.
- One command starts the app.

## UI and UX standard
Work as a senior designer and simulation engineer with 10 years in process simulation software. The result should look like a commercial engineering tool, not a student demo.

Design first: before coding the UI, write `DESIGN.md` with the colour tokens, type scale, spacing scale, components, page layouts and chart style. Build the jaw crusher page as the reference, polish it, then reuse its components for the other machines.

Layout:
- Left navigation grouped by comminution, classification and separation.
- Overview page with a card for each machine.
- Machine page: header with purpose and source; input panel grouped by feed, machine and operating settings; key results as metric cards; a labelled SVG flow schematic; large charts; tabs for data table and theory with properly typeset equations.

Behaviour:
- Sliders paired with number boxes, units shown, tooltips that explain each parameter in plain words.
- Live updates without page reloads, preset scenarios, reset, save a scenario and compare it with the current one, CSV and PNG export.
- Inline validation, warnings when an input is outside the model's valid range, and proper loading, empty and error states.

Visual quality:
- Restrained palette with one accent colour, light and dark themes, consistent spacing and alignment, no emoji, no decorative gradients.
- Charts with labelled axes and units, readable legends, hover values and colour-blind-safe colours.
- Responsive from laptop to large screen, keyboard accessible, sufficient contrast.

Design review: take browser screenshots of every page in both themes, list the weaknesses as a critical reviewer would, fix them, and repeat once more.

## Checks before you finish
- For each model, a pytest test against a book worked example where one exists, otherwise a hand calculation, plus limit checks (recoveries between 0 and 1, mass balance closes, size distributions never decrease).
- Run all tests and launch the app; open every machine page and fix any errors.
- Write `README.md` with setup and run commands, and `MODELS.md` with each model's equations, assumptions, limitations and source.
- End with a short report listing anything that is assumed, simplified or unverified.
