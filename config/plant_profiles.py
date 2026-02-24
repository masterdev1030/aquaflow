import json
import os
from aquaflow.core.models import PlantConfig
from aquaflow.core.enums import TreatmentStage


BUILTIN_PROFILES = {
    "small_conventional": PlantConfig(
        name="Small Conventional WTP",
        capacity_m3_per_day=5000,
        stages=[
            TreatmentStage.INTAKE,
            TreatmentStage.COAGULATION,
            TreatmentStage.FLOCCULATION,
            TreatmentStage.SEDIMENTATION,
            TreatmentStage.FILTRATION,
            TreatmentStage.DISINFECTION,
            TreatmentStage.STORAGE,
        ],
        num_filters=2,
        num_clarifiers=1,
        filter_area_m2=15.0,
        clarifier_area_m2=160.0,
        clear_well_volume_m3=200.0,
    ),
    "medium_conventional": PlantConfig(
        name="Medium Conventional WTP",
        capacity_m3_per_day=50000,
        stages=[
            TreatmentStage.INTAKE,
            TreatmentStage.COAGULATION,
            TreatmentStage.FLOCCULATION,
            TreatmentStage.SEDIMENTATION,
            TreatmentStage.FILTRATION,
            TreatmentStage.DISINFECTION,
            TreatmentStage.PH_ADJUSTMENT,
            TreatmentStage.FLUORIDATION,
            TreatmentStage.STORAGE,
        ],
        num_filters=6,
        num_clarifiers=3,
        filter_area_m2=30.0,
        clarifier_area_m2=500.0,
        clear_well_volume_m3=800.0,
    ),
    "large_direct_filtration": PlantConfig(
        name="Large Direct Filtration WTP",
        capacity_m3_per_day=200000,
        stages=[
            TreatmentStage.INTAKE,
            TreatmentStage.COAGULATION,
            TreatmentStage.FLOCCULATION,
            TreatmentStage.FILTRATION,
            TreatmentStage.DISINFECTION,
            TreatmentStage.PH_ADJUSTMENT,
            TreatmentStage.FLUORIDATION,
            TreatmentStage.STORAGE,
        ],
        num_filters=12,
        num_clarifiers=0,
        filter_area_m2=50.0,
        clarifier_area_m2=0.0,
        clear_well_volume_m3=3000.0,
    ),
}


def load_plant_profile(name_or_path):
    if name_or_path in BUILTIN_PROFILES:
        return BUILTIN_PROFILES[name_or_path]

    if os.path.exists(name_or_path):
        with open(name_or_path) as f:
            data = json.load(f)
        data["stages"] = [TreatmentStage(s) for s in data["stages"]]
        return PlantConfig(**data)

    raise ValueError(f"Unknown profile: {name_or_path}")
