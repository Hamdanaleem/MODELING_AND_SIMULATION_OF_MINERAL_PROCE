"""Mineral processing unit operation models from R.P. King (2nd ed.)."""

from models.ball_mill import DISCHARGE_CONSTANTS, simulate_ball_mill
from models.drum_magnetic import MAG_ORE_PRESETS, simulate_drum_magnetic
from models.flotation import simulate_flotation
from models.hydrocyclone import PARTITION_TYPES, simulate_hydrocyclone
from models.jaw_crusher import MATERIAL_TYPES as JAW_MATERIAL_TYPES, simulate_jaw_crusher
from models.jig import DENSITY_PRESETS, simulate_jig
from models.shaking_table import COAL_PRESETS, TABLE_7_1_MODELS, simulate_shaking_table
from models.whims import DOBBY_REGIMES, simulate_whims

SIMULATORS = {
    "jaw_crusher": simulate_jaw_crusher,
    "ball_mill": simulate_ball_mill,
    "hydrocyclone": simulate_hydrocyclone,
    "jig": simulate_jig,
    "shaking_table": simulate_shaking_table,
    "drum_magnetic": simulate_drum_magnetic,
    "whims": simulate_whims,
    "flotation": simulate_flotation,
}

__all__ = [
    "SIMULATORS",
    "simulate_jaw_crusher",
    "simulate_ball_mill",
    "simulate_hydrocyclone",
    "simulate_jig",
    "simulate_shaking_table",
    "simulate_drum_magnetic",
    "simulate_whims",
    "simulate_flotation",
    "JAW_MATERIAL_TYPES",
    "DISCHARGE_CONSTANTS",
    "PARTITION_TYPES",
    "DENSITY_PRESETS",
    "COAL_PRESETS",
    "TABLE_7_1_MODELS",
    "MAG_ORE_PRESETS",
    "DOBBY_REGIMES",
]
