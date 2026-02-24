from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class WaterQualityParam:
    name: str
    unit: str
    typical_range: Tuple[float, float]
    mcl: Optional[float] = None  # maximum contaminant level
    secondary: bool = False


# EPA primary + secondary standards
PARAM_REGISTRY = {
    "ph": WaterQualityParam("ph", "pH units", (6.5, 8.5), mcl=8.5, secondary=True),
    "turbidity": WaterQualityParam("turbidity", "NTU", (0.0, 1.0), mcl=1.0),
    "chlorine_residual": WaterQualityParam("chlorine_residual", "mg/L", (0.2, 4.0), mcl=4.0),
    "fluoride": WaterQualityParam("fluoride", "mg/L", (0.0, 0.7), mcl=4.0),
    "iron": WaterQualityParam("iron", "mg/L", (0.0, 0.3), mcl=0.3, secondary=True),
    "manganese": WaterQualityParam("manganese", "mg/L", (0.0, 0.05), mcl=0.05, secondary=True),
    "tds": WaterQualityParam("tds", "mg/L", (0.0, 500.0), mcl=500.0, secondary=True),
    "color": WaterQualityParam("color", "Pt-Co", (0.0, 15.0), mcl=15.0, secondary=True),
    "hardness": WaterQualityParam("hardness", "mg/L CaCO3", (0.0, 150.0)),
    "alkalinity": WaterQualityParam("alkalinity", "mg/L CaCO3", (20.0, 200.0)),
    "nitrate": WaterQualityParam("nitrate", "mg/L", (0.0, 10.0), mcl=10.0),
    "ammonia": WaterQualityParam("ammonia", "mg/L", (0.0, 0.5), mcl=None),
    "coliform_total": WaterQualityParam("coliform_total", "CFU/100mL", (0.0, 0.0), mcl=0.0),
    "ecoli": WaterQualityParam("ecoli", "CFU/100mL", (0.0, 0.0), mcl=0.0),
    "toc": WaterQualityParam("toc", "mg/L", (0.0, 4.0), mcl=None),
    "temperature": WaterQualityParam("temperature", "°C", (5.0, 25.0)),
}


def get_parameter_info(name: str) -> WaterQualityParam:
    name = name.lower().strip()
    if name not in PARAM_REGISTRY:
        raise KeyError(f"Unknown parameter: {name}")
    return PARAM_REGISTRY[name]


def classify_value(param_name, value):
    param = get_parameter_info(param_name)
    lo, hi = param.typical_range

    # special case for pH — both bounds matter
    if param_name == "ph":
        if 6.5 <= value <= 8.5:
            return "good"
        if 5.5 <= value <= 9.5:
            return "acceptable"
        return "violation"

    # for params where 0 is ideal (coliforms etc)
    if lo == 0.0 and hi == 0.0:
        if value == 0:
            return "good"
        if param.mcl is not None and value > param.mcl:
            return "violation"
        return "violation"  # any detection = violation for coliforms

    if lo <= value <= hi:
        return "good"

    if param.mcl is not None and value > param.mcl:
        return "violation"

    return "acceptable"
