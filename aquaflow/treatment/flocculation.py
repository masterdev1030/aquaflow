import math

from aquaflow.core.enums import TreatmentStage
from aquaflow.core.models import TreatmentResult
from aquaflow.core.constants import WATER_DENSITY, KINEMATIC_VISCOSITY_20C
from aquaflow.utils.validators import validate_sample, validate_positive


def tapered_g_values(stages=3, G_start=60, G_end=15):
    """Generate tapered G-value sequence.
    Typical: 60 -> 35 -> 15 s^-1 across 3 compartments.
    """
    if stages == 1:
        return [G_start]
    ratio = (G_end / G_start) ** (1.0 / (stages - 1))
    return [round(G_start * ratio ** i, 1) for i in range(stages)]


def gt_product(G_values, detention_per_stage_s):
    total = sum(g * detention_per_stage_s for g in G_values)
    return total


def design_flocculator(flow_rate_m3h, stages=3, total_detention_min=30):
    validate_positive(flow_rate_m3h, "flow_rate")

    det_per_stage_min = total_detention_min / stages
    det_per_stage_s = det_per_stage_min * 60

    G_vals = tapered_g_values(stages)

    # volume per stage
    vol_per_stage = flow_rate_m3h * det_per_stage_min / 60  # m3

    mu = WATER_DENSITY * KINEMATIC_VISCOSITY_20C

    stage_designs = []
    for i, G in enumerate(G_vals):
        power = mu * G**2 * vol_per_stage
        stage_designs.append({
            "stage": i + 1,
            "G_value": G,
            "volume_m3": round(vol_per_stage, 2),
            "detention_min": round(det_per_stage_min, 1),
            "power_watts": round(power, 2),
        })

    Gt = gt_product(G_vals, det_per_stage_s)

    return {
        "stages": stage_designs,
        "total_detention_min": total_detention_min,
        "Gt_product": round(Gt),
        "total_volume_m3": round(vol_per_stage * stages, 2),
        "flow_rate_m3h": flow_rate_m3h,
    }


def paddle_power(Cd, A_paddle, v_paddle, v_water=0.0):
    """P = 0.5 * Cd * A * rho * (vp - vw)^3"""
    v_rel = abs(v_paddle - v_water)
    return 0.5 * Cd * A_paddle * WATER_DENSITY * v_rel ** 3


def floc_settling_velocity(d_floc_mm, density_floc=1020):
    # simplified stokes for floc particles (Re < 1 typically)
    d_m = d_floc_mm / 1000
    delta_rho = density_floc - WATER_DENSITY
    mu = WATER_DENSITY * KINEMATIC_VISCOSITY_20C
    # v = (delta_rho * g * d^2) / (18 * mu_dynamic)
    mu_dyn = mu  # already dynamic viscosity in the product
    vs = (delta_rho * 9.81 * d_m**2) / (18 * mu_dyn)
    return vs  # m/s


def run_flocculation(sample, detention_min=30, G_values=None, stages=3):
    validate_sample(sample)

    if G_values is None:
        G_values = tapered_g_values(stages)

    det_per_stage = detention_min / len(G_values)
    Gt = gt_product(G_values, det_per_stage * 60)

    # TODO: model floc growth kinetics more accurately
    # for now: turbidity reduction is small here, main purpose is floc formation
    # typical 10-20% additional removal during flocculation
    removal = 0.12 + 0.05 * min(Gt / 50000, 1.0)
    out_turb = sample.turbidity * (1 - removal)

    outlet = sample.copy(turbidity=round(out_turb, 2))

    mu = WATER_DENSITY * KINEMATIC_VISCOSITY_20C
    avg_G = sum(G_values) / len(G_values)
    # rough volume estimate from detention and assumed flow
    # energy: P*t, but we don't have flow here, so estimate per unit
    energy_per_m3 = mu * avg_G**2 * detention_min * 60 / 3600 / 1000  # kWh/m3

    return TreatmentResult(
        stage=TreatmentStage.FLOCCULATION,
        inlet=sample,
        outlet=outlet,
        detention_time_min=detention_min,
        energy_kwh=round(energy_per_m3, 4),
        notes=f"Gt={Gt:.0f}, G_vals={G_values}",
    )
