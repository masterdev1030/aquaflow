from enum import Enum


class TreatmentStage(Enum):
    INTAKE = "intake"
    COAGULATION = "coagulation"
    FLOCCULATION = "flocculation"
    SEDIMENTATION = "sedimentation"
    FILTRATION = "filtration"
    DISINFECTION = "disinfection"
    PH_ADJUSTMENT = "ph_adjustment"
    FLUORIDATION = "fluoridation"
    STORAGE = "storage"


class ChemicalType(Enum):
    ALUM = "aluminum_sulfate"
    FERRIC_CHLORIDE = "ferric_chloride"
    POLYMER = "polymer"
    LIME = "lime"
    SODA_ASH = "soda_ash"
    CHLORINE = "chlorine_gas"
    SODIUM_HYPOCHLORITE = "sodium_hypochlorite"
    FLUOROSILICIC_ACID = "fluorosilicic_acid"
    PAC = "polyaluminum_chloride"
    POTASSIUM_PERMANGANATE = "potassium_permanganate"
    CARBON_DIOXIDE = "carbon_dioxide"
    CAUSTIC_SODA = "caustic_soda"


class WaterSource(Enum):
    RIVER = "river"
    LAKE = "lake"
    RESERVOIR = "reservoir"
    GROUNDWELL = "groundwell"
    SPRING = "spring"


class AlarmLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class FilterMedia(Enum):
    SAND = "sand"
    GAC = "granular_activated_carbon"
    ANTHRACITE = "anthracite"
    DUAL_MEDIA = "dual_media"


class DisinfectionMethod(Enum):
    CHLORINE_GAS = "chlorine_gas"
    SODIUM_HYPO = "sodium_hypochlorite"
    UV = "uv"
    OZONE = "ozone"
    CHLORAMINE = "chloramine"
