import math
from dataclasses import dataclass, field
from typing import List

from aquaflow.core.enums import ChemicalType
from aquaflow.core.models import WaterSample
from aquaflow.utils.validators import validate_sample


@dataclass
class JarTestResult:
    dose_mg_l: float
    turbidity_out: float
    ph_out: float
    removal_pct: float
    floc_size: str = ""  # qualitative: pin, small, medium, large


def _model_turbidity_response(sample, dose, chemical):
    """Empirical dose-response model.
    Turbidity removal follows a curve: underdose -> optimal -> overdose (restabilization)
    """
    turb = sample.turbidity

    if chemical in (ChemicalType.ALUM, ChemicalType.PAC):
        # optimal dose around 4-5 * sqrt(turbidity)
        optimal = 4.5 * math.sqrt(turb)
        width = optimal * 0.6
    elif chemical == ChemicalType.FERRIC_CHLORIDE:
        optimal = 2.8 * math.sqrt(turb)
        width = optimal * 0.5
    else:
        optimal = 3.0 * math.sqrt(turb)
        width = optimal * 0.55

    # gaussian-ish response curve centered on optimal dose
    x = (dose - optimal) / width if width > 0 else 0
    removal = 0.92 * math.exp(-0.5 * x * x)

    # overdose causes restabilization (charge reversal)
    if dose > optimal * 2:
        penalty = 0.3 * ((dose - optimal * 2) / optimal)
        removal = max(removal - penalty, 0.05)

    out_turb = turb * (1 - removal)
    return max(out_turb, 0.1), removal


def _estimate_ph_change(sample, dose, chemical):
    if chemical == ChemicalType.ALUM:
        return sample.ph - dose * 0.003
    elif chemical == ChemicalType.FERRIC_CHLORIDE:
        return sample.ph - dose * 0.002
    elif chemical == ChemicalType.PAC:
        return sample.ph - dose * 0.001
    return sample.ph


def _floc_size_label(removal_pct):
    if removal_pct > 0.80:
        return "large"
    elif removal_pct > 0.60:
        return "medium"
    elif removal_pct > 0.30:
        return "small"
    return "pin"


def simulate_jar_test(sample: WaterSample, chemical: ChemicalType,
                      doses: List[float] = None):
    validate_sample(sample)

    if doses is None:
        base = 4 * math.sqrt(sample.turbidity)
        doses = [round(base * f, 1) for f in [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]]

    results = []
    for d in doses:
        out_turb, removal = _model_turbidity_response(sample, d, chemical)
        ph_out = _estimate_ph_change(sample, d, chemical)
        results.append(JarTestResult(
            dose_mg_l=d,
            turbidity_out=round(out_turb, 2),
            ph_out=round(ph_out, 2),
            removal_pct=round(removal * 100, 1),
            floc_size=_floc_size_label(removal),
        ))

    return results


def find_optimal_dose(results: List[JarTestResult]):
    if not results:
        return None

    best = min(results, key=lambda r: r.turbidity_out)
    return {
        "optimal_dose": best.dose_mg_l,
        "turbidity_achieved": best.turbidity_out,
        "removal_pct": best.removal_pct,
        "ph_at_optimal": best.ph_out,
    }


def results_table(results: List[JarTestResult]):
    """Format jar test results as list of dicts (for CSV export etc.)"""
    return [
        {
            "dose_mg_l": r.dose_mg_l,
            "turbidity_ntu": r.turbidity_out,
            "removal_%": r.removal_pct,
            "ph": r.ph_out,
            "floc": r.floc_size,
        }
        for r in results
    ]
