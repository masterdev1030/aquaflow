from aquaflow.core.constants import (
    WHO_PH_MIN, WHO_PH_MAX, WHO_TURBIDITY, WHO_IRON,
    WHO_MANGANESE, WHO_COLOR, WHO_TDS, WHO_FLUORIDE,
)
from aquaflow.utils.validators import validate_sample
from aquaflow.utils.math_helpers import clamp


PARAM_WEIGHTS = {
    "turbidity": 0.25,
    "ph": 0.15,
    "color": 0.10,
    "iron": 0.10,
    "manganese": 0.08,
    "tds": 0.08,
    "ammonia": 0.10,
    "toc": 0.07,
    "coliform": 0.07,
}


def _score_param(value, ideal, bad):
    """0 = ideal, 100 = terrible"""
    if bad == ideal:
        return 0
    raw = abs(value - ideal) / abs(bad - ideal) * 100
    return clamp(raw, 0, 100)


def assess_quality(sample):
    validate_sample(sample)

    scores = {}
    scores["turbidity"] = _score_param(sample.turbidity, 0, 100)
    scores["ph"] = _score_param(sample.ph, 7.0, 4.0)  # distance from neutral
    scores["color"] = _score_param(sample.color, 0, 75)
    scores["iron"] = _score_param(sample.iron, 0, 3.0)
    scores["manganese"] = _score_param(sample.manganese, 0, 1.0)
    scores["tds"] = _score_param(sample.tds, 0, 2000)
    scores["ammonia"] = _score_param(sample.ammonia, 0, 5.0)
    scores["toc"] = _score_param(sample.toc, 0, 15.0)
    scores["coliform"] = min(sample.coliform_total / 10, 100)

    weighted = sum(scores[k] * PARAM_WEIGHTS[k] for k in PARAM_WEIGHTS)

    return {
        "individual_scores": scores,
        "overall_score": round(weighted, 1),
        "grade": _grade(weighted),
    }


def _grade(score):
    if score < 15:
        return "excellent"
    elif score < 30:
        return "good"
    elif score < 50:
        return "fair"
    elif score < 70:
        return "poor"
    return "very_poor"


def classify_treatment_difficulty(sample):
    validate_sample(sample)

    factors = []
    difficulty = 0

    if sample.turbidity > 50:
        factors.append("high_turbidity")
        difficulty += 2
    elif sample.turbidity > 10:
        factors.append("moderate_turbidity")
        difficulty += 1

    if sample.ph < 6.0 or sample.ph > 8.5:
        factors.append("extreme_ph")
        difficulty += 2

    if sample.color > 30:
        factors.append("high_color")
        difficulty += 1

    if sample.iron > 1.0:
        factors.append("iron_removal_needed")
        difficulty += 1

    if sample.manganese > 0.3:
        factors.append("manganese_removal_needed")
        difficulty += 1

    if sample.ammonia > 1.0:
        factors.append("ammonia_present")
        difficulty += 1

    if sample.toc > 4.0:
        factors.append("high_organics")
        difficulty += 2

    if sample.coliform_total > 1000:
        factors.append("high_microbial")
        difficulty += 2

    if difficulty <= 2:
        level = "easy"
    elif difficulty <= 5:
        level = "moderate"
    elif difficulty <= 8:
        level = "difficult"
    else:
        level = "very_difficult"

    return {"difficulty": level, "score": difficulty, "factors": factors}


def seasonal_adjustment(sample, month: int):
    """Adjust expected water quality for seasonal variation.
    Spring runoff (March-May) = higher turbidity, lower temp.
    Summer = warmer, possible algae (higher TOC).
    """
    if not 1 <= month <= 12:
        raise ValueError(f"month must be 1-12, got {month}")

    turb_mult = 1.0
    temp_offset = 0.0
    toc_mult = 1.0

    if month in (3, 4, 5):
        turb_mult = 2.5
        temp_offset = -3.0
    elif month in (6, 7, 8):
        temp_offset = 5.0
        toc_mult = 1.4
    elif month in (9, 10, 11):
        turb_mult = 1.2
    # winter: default multipliers fine

    adjusted = sample.copy(
        turbidity=round(sample.turbidity * turb_mult, 2),
        temperature=round(max(sample.temperature + temp_offset, 0.5), 1),
        toc=round(sample.toc * toc_mult, 2),
    )
    return adjusted
