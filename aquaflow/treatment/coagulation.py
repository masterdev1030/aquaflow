import math
from datetime import datetime

from aquaflow.core.enums import TreatmentStage, ChemicalType
from aquaflow.core.models import WaterSample, ChemicalDose, TreatmentResult
from aquaflow.core.constants import (
    WATER_DENSITY, ALUM_DOSE_MIN, ALUM_DOSE_MAX,
    FERRIC_DOSE_MIN, FERRIC_DOSE_MAX, KINEMATIC_VISCOSITY_20C,
)
from aquaflow.core.exceptions import DoseExceededError
from aquaflow.utils.validators import validate_sample, validate_positive
from aquaflow.utils.math_helpers import clamp, interpolate_linear


def calculate_alum_dose(sample: WaterSample, target_turbidity=1.0):
    """Empirical alum dose from raw water characteristics.
    Based on regression of jar test data — turbidity, pH, alkalinity all factor in.
    """
    validate_sample(sample)
    validate_positive(target_turbidity, "target_turbidity")

    # base dose scales with turbidity^0.5 (Schulze-Hardy approximation for
    # divalent/trivalent coagulant effectiveness vs particle concentration)
    base = 4.5 * math.sqrt(sample.turbidity)

    # pH correction — alum works best pH 5.5-7.5, penalty outside
    ph_factor = 1.0
    if sample.ph < 6.0:
        ph_factor = 1.3
    elif sample.ph > 7.5:
        ph_factor = 1.0 + 0.15 * (sample.ph - 7.5)

    # low alkalinity means less buffering, need more coag
    alk_factor = 1.0
    if sample.alkalinity < 50:
        alk_factor = 1.2
    elif sample.alkalinity > 200:
        alk_factor = 0.85

    # cold water = slower kinetics
    temp_factor = 1.0 if sample.temperature >= 15 else 1.0 + 0.02 * (15 - sample.temperature)

    dose = base * ph_factor * alk_factor * temp_factor
    dose = clamp(dose, ALUM_DOSE_MIN, ALUM_DOSE_MAX)
    return round(dose, 1)


def calculate_ferric_dose(sample, target_turbidity=1.0):
    validate_sample(sample)

    # ferric chloride is roughly 2x more effective mole-for-mole than alum
    # (trivalent iron, higher charge density)
    base = 2.8 * math.sqrt(sample.turbidity)

    ph_factor = 1.0
    if sample.ph < 5.5 or sample.ph > 8.5:
        ph_factor = 1.25

    if sample.alkalinity < 40:
        base *= 1.15

    dose = base * ph_factor
    dose = clamp(dose, FERRIC_DOSE_MIN, FERRIC_DOSE_MAX)
    return round(dose, 1)


def flash_mix_power(volume_m3, G_value=900):
    """Power needed for rapid mix basin.
    P = mu * G^2 * V where mu is dynamic viscosity.
    Typical G for flash mix: 700-1000 s^-1
    """
    validate_positive(volume_m3, "volume")
    mu = WATER_DENSITY * KINEMATIC_VISCOSITY_20C  # dynamic viscosity
    power_w = mu * (G_value ** 2) * volume_m3
    return round(power_w, 1)


def camp_number(G_value, detention_time_s):
    return G_value * detention_time_s


def jar_test_curve(doses, turbidities):
    """Fit dose-response data from jar tests to find optimal dose.
    Returns dict with optimal dose and predicted turbidity at each point.
    """
    if len(doses) != len(turbidities):
        raise ValueError("doses and turbidities must have same length")

    min_turb = min(turbidities)
    opt_idx = turbidities.index(min_turb)

    return {
        "optimal_dose": doses[opt_idx],
        "min_turbidity": min_turb,
        "doses": doses,
        "turbidities": turbidities,
    }


def predict_turbidity(dose, jar_doses, jar_turbidities):
    return interpolate_linear(dose, jar_doses, jar_turbidities)


def run_coagulation(sample, dose_mg_l, flow_rate_m3h, chemical=ChemicalType.ALUM):
    validate_sample(sample)
    validate_positive(dose_mg_l, "dose")
    validate_positive(flow_rate_m3h, "flow_rate")

    max_dose = ALUM_DOSE_MAX if chemical == ChemicalType.ALUM else FERRIC_DOSE_MAX
    if dose_mg_l > max_dose:
        raise DoseExceededError(chemical.value, dose_mg_l, max_dose)

    # turbidity removal in coag stage is modest — mostly destabilization
    # real removal happens in floc/sed, but we get ~15-30%
    removal_frac = 0.15 + 0.10 * min(dose_mg_l / 40, 1.0)
    if sample.turbidity > 100:
        removal_frac *= 0.85  # very high turb, less efficient at this stage

    out_turb = sample.turbidity * (1 - removal_frac)

    # pH drops from alum hydrolysis: ~1 mg/L alum consumes ~0.5 mg/L alkalinity as CaCO3
    # pH drop approx 0.003 per mg/L alum for typical water
    if chemical == ChemicalType.ALUM:
        ph_drop = dose_mg_l * 0.003
    else:
        ph_drop = dose_mg_l * 0.002
    out_ph = max(sample.ph - ph_drop, 4.0)

    # alkalinity consumed
    alk_consumed = dose_mg_l * 0.45 if chemical == ChemicalType.ALUM else dose_mg_l * 0.35
    out_alk = max(sample.alkalinity - alk_consumed, 0)

    outlet = sample.copy(
        turbidity=round(out_turb, 2),
        ph=round(out_ph, 2),
        alkalinity=round(out_alk, 1),
    )

    chem_dose = ChemicalDose(
        chemical=chemical,
        dose_mg_per_l=dose_mg_l,
        flow_rate_m3h=flow_rate_m3h,
    )

    # flash mix — typically 30-60s detention
    detention = 0.75  # min
    mix_vol = flow_rate_m3h * detention / 60
    energy = flash_mix_power(mix_vol) * detention * 60 / 3600 / 1000  # kWh

    return TreatmentResult(
        stage=TreatmentStage.COAGULATION,
        inlet=sample,
        outlet=outlet,
        chemicals_used=[chem_dose],
        detention_time_min=detention,
        energy_kwh=round(energy, 4),
    )
