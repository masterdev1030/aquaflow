import math

from aquaflow.core.enums import TreatmentStage, ChemicalType, DisinfectionMethod
from aquaflow.core.models import WaterSample, ChemicalDose, TreatmentResult
from aquaflow.core.constants import CT_GIARDIA_3LOG, CT_VIRUS_4LOG
from aquaflow.core.exceptions import ComplianceError
from aquaflow.utils.validators import validate_sample, validate_positive
from aquaflow.utils.math_helpers import interpolate_linear


# T10/T ratios for different baffle conditions
BAFFLE_FACTORS = {
    "unbaffled": 0.1,
    "poor": 0.3,
    "average": 0.5,
    "superior": 0.7,
    "plug_flow": 1.0,
}


def calculate_ct(residual_mg_l, contact_time_min):
    return residual_mg_l * contact_time_min


def effective_contact_time(volume_m3, flow_m3h, baffle="average"):
    t_theoretical = volume_m3 / flow_m3h * 60  # min
    factor = BAFFLE_FACTORS.get(baffle, 0.5)
    return t_theoretical * factor


def required_ct(temp_c, target="giardia_3log"):
    """Lookup required CT from tables, interpolating for temperature."""
    if target == "giardia_3log":
        table = CT_GIARDIA_3LOG
    elif target == "virus_4log":
        table = CT_VIRUS_4LOG
    else:
        raise ValueError(f"Unknown target: {target}")

    temps = sorted(table.keys())
    cts = [table[t] for t in temps]
    return interpolate_linear(temp_c, temps, cts)


def check_ct_compliance(ct_actual, temp_c, target="giardia_3log"):
    ct_req = required_ct(temp_c, target)
    ratio = ct_actual / ct_req if ct_req > 0 else float('inf')
    return {
        "ct_actual": round(ct_actual, 2),
        "ct_required": round(ct_req, 2),
        "ratio": round(ratio, 3),
        "compliant": ratio >= 1.0,
        "target": target,
    }


def chlorine_demand(sample):
    """Estimate chlorine demand from water quality.
    Ammonia, TOC, iron, manganese all consume chlorine.
    """
    demand = 0.0
    demand += sample.ammonia * 7.6  # breakpoint: ~7.6 mg Cl2 per mg NH3-N
    demand += sample.toc * 0.6
    demand += sample.iron * 0.64  # stoichiometric Fe2+ oxidation
    demand += sample.manganese * 1.29
    demand += sample.turbidity * 0.01  # minor contribution
    return round(demand, 2)


def required_chlorine_dose(sample, target_residual=0.5):
    demand = chlorine_demand(sample)
    return round(demand + target_residual, 2)


def breakpoint_curve(ammonia_mg_l, cl2_doses):
    """Model breakpoint chlorination.
    Returns residual at each dose point.
    Breakpoint occurs at ~7.6:1 Cl2:NH3-N ratio.
    """
    breakpoint = ammonia_mg_l * 7.6
    results = []

    for dose in cl2_doses:
        if dose <= breakpoint * 0.5:
            # combined residual formation zone
            residual = dose * 0.3
            form = "combined"
        elif dose <= breakpoint:
            # destroying combined chlorine
            residual = max(0.0, dose * 0.3 - (dose - breakpoint * 0.5) * 0.5)
            form = "destruction"
        else:
            # past breakpoint — free residual builds
            residual = dose - breakpoint
            form = "free"

        results.append({
            "dose": dose,
            "residual": round(max(residual, 0), 3),
            "form": form,
        })

    return {"breakpoint_dose": round(breakpoint, 2), "curve": results}


def uv_dose_for_log_inactivation(target_organism="giardia", log_inact=3):
    # UV doses in mJ/cm2 per log inactivation
    uv_table = {
        "giardia": 2.1,       # very UV-susceptible
        "crypto": 3.0,
        "virus": 40.0,        # adenovirus needs high dose
        "ecoli": 6.0,
        "legionella": 9.0,
    }
    per_log = uv_table.get(target_organism, 10.0)
    return per_log * log_inact


def run_disinfection(sample, method, dose, contact_time_min, flow_rate_m3h=None):
    validate_sample(sample)
    validate_positive(dose, "dose")
    validate_positive(contact_time_min, "contact_time")

    outlet_data = {}

    if method in (DisinfectionMethod.CHLORINE_GAS, DisinfectionMethod.SODIUM_HYPO,
                  DisinfectionMethod.CHLORAMINE):
        demand = chlorine_demand(sample)
        residual = max(dose - demand, 0.0)
        ct = calculate_ct(residual, contact_time_min)

        outlet_data["chlorine_residual"] = round(residual, 3)

        chemical = (ChemicalType.CHLORINE if method == DisinfectionMethod.CHLORINE_GAS
                    else ChemicalType.SODIUM_HYPOCHLORITE)

        chemicals = [ChemicalDose(
            chemical=chemical,
            dose_mg_per_l=dose,
            flow_rate_m3h=flow_rate_m3h or 0,
        )]

        notes = f"CT={ct:.1f}, residual={residual:.2f} mg/L"

    elif method == DisinfectionMethod.UV:
        # dose here is in mJ/cm2
        log_giardia = dose / 2.1
        log_crypto = dose / 3.0
        chemicals = []
        notes = f"UV={dose} mJ/cm2, Giardia {log_giardia:.1f}-log, Crypto {log_crypto:.1f}-log"
    else:
        chemicals = []
        notes = f"method={method.value}, dose={dose}"

    # disinfection doesn't really change turbidity
    outlet = sample.copy(**outlet_data)

    return TreatmentResult(
        stage=TreatmentStage.DISINFECTION,
        inlet=sample,
        outlet=outlet,
        chemicals_used=chemicals,
        detention_time_min=contact_time_min,
        notes=notes,
    )
