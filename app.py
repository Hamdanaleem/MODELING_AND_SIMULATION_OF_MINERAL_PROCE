"""FastAPI backend for Mineral Processing Unit Simulators (R.P. King, 2nd ed.)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from models.ball_mill import simulate_ball_mill
from models.drum_magnetic import simulate_drum_magnetic
from models.flotation import simulate_flotation
from models.hydrocyclone import simulate_hydrocyclone
from models.jaw_crusher import simulate_jaw_crusher
from models.jig import simulate_jig
from models.shaking_table import simulate_shaking_table
from models.whims import simulate_whims

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="ModSim Lab — Mineral Processing Simulators",
    description="Unit operation simulators based strictly on R.P. King, Modeling and Simulation of Mineral Processing Systems (2nd ed.).",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# --- Pydantic Request Schemas ---

class JawCrusherInput(BaseModel):
    gape_mm: float = Field(900.0, gt=0)
    oss_mm: float = Field(120.0, gt=0)
    css_mm: float = Field(95.0, gt=0)
    feed_f80_mm: float = Field(550.0, gt=0)
    feed_d50_mm: float = Field(320.0, gt=0)
    material_type: str = "average"
    p_t_pct: float | None = None
    throughput_tph: float = Field(450.0, gt=0)


class BallMillInput(BaseModel):
    diameter_m: float = Field(3.51, gt=0)
    belly_length_m: float = Field(4.11, gt=0)
    centerline_length_m: float = Field(4.11, gt=0)
    trunnion_diameter_m: float = Field(0.90, gt=0)
    discharge_type: Literal["overflow", "grate", "sag_overflow"] = "overflow"
    fraction_critical_speed: float = Field(0.72, gt=0)
    total_charge_filling: float = Field(0.35, gt=0)
    ball_filling: float = Field(0.35, ge=0)
    voidage: float = Field(0.40, gt=0)
    void_slurry_fill: float = Field(1.00, ge=0)
    slurry_solids_vol_frac: float = Field(0.45, ge=0)
    ball_density_kg_m3: float = Field(7800.0, gt=0)
    ore_density_kg_m3: float = Field(2700.0, gt=0)
    effective_length_model: Literal["morrell", "austin"] = "morrell"


class HydrocycloneInput(BaseModel):
    cyclone_diameter_m: float = Field(0.38, gt=0)
    inlet_diameter_m: float = Field(0.10, gt=0)
    vortex_finder_m: float = Field(0.152, gt=0)
    spigot_diameter_m: float = Field(0.076, gt=0)
    vortex_spigot_dist_m: float = Field(1.281, gt=0)
    feed_head_m: float = Field(3.81, gt=0)
    n_cyclones: int = Field(3, ge=1)
    solids_feed_tph: float = Field(418.0, gt=0)
    feed_solids_wt_pct: float = Field(66.9, gt=0)
    solids_density_kg_m3: float = Field(2700.0, gt=0)
    fluid_density_kg_m3: float = Field(1000.0, gt=0)
    feed_d50_um: float = Field(220.0, gt=0)
    feed_slope: float = Field(1.25, gt=0)
    partition_type: Literal["rosin_rammler", "exponential_sum", "logistic"] = "rosin_rammler"
    cal_flow_split: float = Field(1.0, gt=0)
    cal_d50: float = Field(1.0, gt=0)
    cal_sharpness: float = Field(1.0, gt=0)


class JigInput(BaseModel):
    num_stages: int = Field(1, ge=1, le=2)
    alpha_stage1: float = Field(0.03, ge=0)
    cut_height_stage1: float = Field(0.56, gt=0, lt=1)
    kappa_stage1: float = Field(0.50, ge=0)
    delta_stage1: float = Field(0.05, ge=0)
    alpha_stage2: float = Field(0.091, ge=0)
    cut_height_stage2: float = Field(0.39, gt=0, lt=1)
    kappa_stage2: float = Field(0.50, ge=0)
    delta_stage2: float = Field(0.05, ge=0)
    feed_tph: float = Field(250.0, gt=0)
    density_preset: str = "coal_9"
    velocity_mode: Literal["continuous", "uniform"] = "continuous"


class ShakingTableInput(BaseModel):
    target_sg: float = Field(1.60, gt=1.05)
    a_param: float = Field(0.97, gt=0)
    b_param: float = Field(0.30, ge=0)
    c_param: float = Field(7.70, ge=0)
    partition_model: str = "type_3"
    f1_size_factor: float = Field(1.00, gt=0)
    f2_equip_factor: float = Field(1.00, gt=0)
    f3_guarantee: float = Field(1.15, gt=0)
    alpha_short_sinks: float = Field(0.02, ge=0)
    beta_short_floats: float = Field(0.02, ge=0)
    feed_tph: float = Field(12.0, gt=0)
    coal_preset: str = "standard_coal"


class DrumMagneticInput(BaseModel):
    drum_radius_m: float = Field(0.45, gt=0)
    drum_width_m: float = Field(1.50, gt=0)
    drum_rpm: float = Field(42.0, gt=0)
    field_h0_ka_m: float = Field(80.0, gt=0)
    pole_pitch_angle_deg: float = Field(30.0, gt=0)
    tailing_splitter_deg: float = Field(35.0, ge=0)
    middling_splitter_deg: float = Field(75.0, gt=0)
    bed_depth_mm: float = Field(4.0, gt=0)
    bulk_density_kg_m3: float = Field(2200.0, gt=0)
    demag_factor: float = Field(0.333, ge=0)
    field_spread_cv: float = Field(0.22, gt=0)
    ore_preset: str = "magnetite_silica"


class WhimsInput(BaseModel):
    field_h_t: float = Field(1.10, gt=0)
    saturation_hs_t: float = Field(1.80, gt=0)
    slurry_velocity_m_s: float = Field(0.12, gt=0)
    matrix_loading: float = Field(0.05, gt=0)
    param_regime: str = "high_kappa"
    vol_susceptibility: float = Field(0.0082, gt=0)
    gangue_susceptibility: float = Field(1.64e-5, ge=0)
    entrapment_frac: float = Field(0.02, ge=0)
    feed_tph: float = Field(40.0, gt=0)
    head_grade_pct: float = Field(25.0, gt=0)


class FlotationInput(BaseModel):
    cell_volume_m3: float = Field(25.0, gt=0)
    pulp_volume_frac: float = Field(0.85, gt=0)
    air_flow_m3_min: float = Field(15.0, gt=0)
    bubble_diameter_mm: float = Field(1.20, gt=0)
    bubble_res_time_s: float = Field(4.0, gt=0)
    froth_transmission: float = Field(0.65, gt=0)
    conc_solids_pct: float = Field(30.0, gt=0)
    feed_solids_tph: float = Field(100.0, gt=0)
    feed_solids_pct: float = Field(32.0, gt=0)
    k_valuable_mm_s: float = Field(0.08, ge=0)
    k_gangue_mm_s: float = Field(0.004, ge=0)
    d_pm_um: float = Field(45.0, gt=0)
    d_pmax_um: float = Field(220.0, gt=0)
    non_floatable_val_pct: float = Field(5.0, ge=0)
    non_floatable_gangue_pct: float = Field(40.0, ge=0)
    feed_valuable_grade_pct: float = Field(4.0, gt=0)
    rho_valuable_kg_m3: float = Field(4200.0, gt=0)
    rho_gangue_kg_m3: float = Field(2650.0, gt=0)


DISPATCH: dict[str, tuple[type[BaseModel], Any]] = {
    "jaw_crusher": (JawCrusherInput, simulate_jaw_crusher),
    "ball_mill": (BallMillInput, simulate_ball_mill),
    "hydrocyclone": (HydrocycloneInput, simulate_hydrocyclone),
    "jig": (JigInput, simulate_jig),
    "shaking_table": (ShakingTableInput, simulate_shaking_table),
    "drum_magnetic": (DrumMagneticInput, simulate_drum_magnetic),
    "whims": (WhimsInput, simulate_whims),
    "flotation": (FlotationInput, simulate_flotation),
}

MACHINE_CATALOG = [
    {"id": "jaw_crusher", "name": "Jaw Crusher", "group": "Comminution", "section": "Sec. 5.6.1 (PDF pp. 185-187)"},
    {"id": "ball_mill", "name": "Ball Mill", "group": "Comminution", "section": "Sec. 5.7.2-5.7.3 (PDF pp. 198-205)"},
    {"id": "hydrocyclone", "name": "Hydrocyclone", "group": "Classification", "section": "Sec. 4.6.2-4.6.3 (PDF pp. 143-156)"},
    {"id": "jig", "name": "Continuous Jig", "group": "Separation", "section": "Sec. 7.3.1-7.3.4 (PDF pp. 240-255)"},
    {"id": "shaking_table", "name": "Shaking Table", "group": "Separation", "section": "Sec. 7.2 & 7.4 (PDF pp. 235-237, 262-265)"},
    {"id": "drum_magnetic", "name": "Drum Magnetic Separator", "group": "Separation", "section": "Sec. 8.5.1-8.5.2 (PDF pp. 284-288)"},
    {"id": "whims", "name": "WHIMS", "group": "Separation", "section": "Sec. 8.6 (PDF pp. 288-290)"},
    {"id": "flotation", "name": "Froth Flotation", "group": "Separation", "section": "Sec. 9.8 (PDF pp. 349-359)"},
]


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "machines": len(DISPATCH)}


@app.get("/api/machines")
def list_machines() -> dict[str, Any]:
    return {"machines": MACHINE_CATALOG}


@app.post("/api/simulate/{machine_id}")
def simulate_machine(machine_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    if machine_id not in DISPATCH:
        raise HTTPException(status_code=404, detail=f"Unknown machine '{machine_id}'.")
    schema_cls, fn = DISPATCH[machine_id]
    try:
        validated = schema_cls(**payload)
        return fn(**validated.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
