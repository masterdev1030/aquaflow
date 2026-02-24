import math
from aquaflow.core.models import WaterSample
from aquaflow.utils.validators import validate_sample
from .parameters import classify_value, PARAM_REGISTRY
from .compliance import check_compliance

# WQI sub-index weights (NSF-style simplified)
_WQI_WEIGHTS = {
    "ph": 0.17,
    "turbidity": 0.15,
    "tds": 0.12,
    "temperature": 0.10,
    "nitrate": 0.10,
    "coliform_total": 0.16,
    "chlorine_residual": 0.10,
    "hardness": 0.10,
}

SAMPLE_FIELDS = {
    "ph", "turbidity", "temperature", "alkalinity", "hardness",
    "tds", "chlorine_residual", "fluoride", "iron", "manganese",
    "color", "coliform_total", "ecoli", "ammonia", "nitrate", "toc",
}


def analyze_sample(sample: WaterSample, standard="EPA"):
    validate_sample(sample)
    violations = check_compliance(sample, standard)

    classifications = {}
    for field in SAMPLE_FIELDS:
        val = getattr(sample, field, None)
        if val is not None and field in PARAM_REGISTRY:
            classifications[field] = {
                "value": val,
                "unit": PARAM_REGISTRY[field].unit,
                "classification": classify_value(field, val),
            }

    wqi = calculate_wqi(sample)

    return {
        "timestamp": sample.timestamp.isoformat(),
        "source": sample.source.value,
        "wqi": wqi,
        "wqi_rating": _wqi_rating(wqi),
        "parameters": classifications,
        "violations": violations,
        "is_potable": sample.is_potable,
    }


def _sub_index_ph(ph):
    if 7.0 <= ph <= 7.5:
        return 100
    deviation = min(abs(ph - 7.0), abs(ph - 7.5))
    return max(0, 100 - deviation * 30)


def _sub_index_turbidity(ntu):
    if ntu <= 0.5:
        return 100
    if ntu <= 1.0:
        return 85
    if ntu <= 5.0:
        return 60 - (ntu - 1) * 10
    return max(0, 20 - ntu)


def _sub_index_generic(value, ideal_max):
    """Simple ratio-based sub-index for most params."""
    if ideal_max <= 0:
        return 100 if value == 0 else 0
    ratio = value / ideal_max
    if ratio <= 0.5:
        return 100
    if ratio <= 1.0:
        return 100 - (ratio - 0.5) * 100
    return max(0, 50 - (ratio - 1.0) * 50)


def calculate_wqi(sample):
    """NSF-style water quality index, 0-100."""
    sub_indices = {}

    sub_indices["ph"] = _sub_index_ph(sample.ph)
    sub_indices["turbidity"] = _sub_index_turbidity(sample.turbidity)
    sub_indices["tds"] = _sub_index_generic(sample.tds, 500)
    sub_indices["nitrate"] = _sub_index_generic(sample.nitrate, 10)
    sub_indices["hardness"] = _sub_index_generic(sample.hardness, 300)

    # temperature deviation from 20C ideal
    temp_dev = abs(sample.temperature - 20)
    sub_indices["temperature"] = max(0, 100 - temp_dev * 5)

    # chlorine: want 0.2-2.0 mg/L
    cl = sample.chlorine_residual
    if 0.2 <= cl <= 2.0:
        sub_indices["chlorine_residual"] = 100
    elif cl < 0.2:
        sub_indices["chlorine_residual"] = cl / 0.2 * 70
    else:
        sub_indices["chlorine_residual"] = max(0, 100 - (cl - 2) * 25)

    # coliform
    if sample.coliform_total == 0:
        sub_indices["coliform_total"] = 100
    else:
        sub_indices["coliform_total"] = max(0, 100 - math.log10(sample.coliform_total + 1) * 40)

    # weighted sum
    wqi = 0.0
    total_weight = 0.0
    for param, weight in _WQI_WEIGHTS.items():
        if param in sub_indices:
            wqi += sub_indices[param] * weight
            total_weight += weight

    if total_weight > 0:
        wqi /= total_weight

    return round(wqi, 1)


def _wqi_rating(wqi):
    if wqi >= 90:
        return "excellent"
    if wqi >= 70:
        return "good"
    if wqi >= 50:
        return "fair"
    if wqi >= 25:
        return "poor"
    return "very_poor"


def compare_samples(sample1: WaterSample, sample2: WaterSample):
    diffs = {}
    for field in SAMPLE_FIELDS:
        v1 = getattr(sample1, field)
        v2 = getattr(sample2, field)
        if v1 != v2:
            change = v2 - v1
            pct = (change / v1 * 100) if v1 != 0 else float('inf')
            diffs[field] = {
                "before": v1,
                "after": v2,
                "change": round(change, 4),
                "pct_change": round(pct, 1),
            }

    wqi1 = calculate_wqi(sample1)
    wqi2 = calculate_wqi(sample2)

    return {
        "parameter_changes": diffs,
        "wqi_before": wqi1,
        "wqi_after": wqi2,
        "wqi_change": round(wqi2 - wqi1, 1),
        "improved": wqi2 > wqi1,
    }
