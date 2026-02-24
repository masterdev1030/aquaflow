import math

from aquaflow.core.enums import TreatmentStage
from aquaflow.core.models import TreatmentResult
from aquaflow.core.constants import (
    WATER_DENSITY, GRAVITY, KINEMATIC_VISCOSITY_20C,
    OVERFLOW_RATE_CONVENTIONAL, OVERFLOW_RATE_TUBE_SETTLER,
)
from aquaflow.core.exceptions import HydraulicError
from aquaflow.utils.validators import validate_sample, validate_positive


def kinematic_viscosity(temp_c):
    # empirical fit for water, valid ~5-35C
    return 1.787e-6 * math.exp(-0.0268 * temp_c)


def stokes_velocity(particle_dia_m, density_diff_kg_m3, temp_c=20):
    """v_s = (rho_p - rho_w) * g * d^2 / (18 * mu)"""
    nu = kinematic_viscosity(temp_c)
    mu = WATER_DENSITY * nu
    vs = density_diff_kg_m3 * GRAVITY * particle_dia_m**2 / (18 * mu)
    return vs


def overflow_rate(flow_m3h, area_m2):
    validate_positive(flow_m3h, "flow")
    validate_positive(area_m2, "area")
    return flow_m3h / area_m2


def check_overflow_rate(flow_m3h, area_m2, is_tube_settler=False):
    vor = overflow_rate(flow_m3h, area_m2)
    limit = OVERFLOW_RATE_TUBE_SETTLER if is_tube_settler else OVERFLOW_RATE_CONVENTIONAL
    ok = vor <= limit
    return {
        "overflow_rate_m3_m2_h": round(vor, 3),
        "limit": limit,
        "acceptable": ok,
    }


def weir_loading_rate(flow_m3h, weir_length_m):
    validate_positive(weir_length_m, "weir_length")
    return flow_m3h / weir_length_m  # m3/h per m


def detention_time(volume_m3, flow_m3h):
    return volume_m3 / flow_m3h * 60  # minutes


def ideal_removal_efficiency(vor_m3_m2_h, particle_vs_m_s):
    """Fraction removed = v_s / (overflow rate converted to m/s)"""
    vor_m_s = vor_m3_m2_h / 3600
    if vor_m_s == 0:
        return 1.0
    ratio = particle_vs_m_s / vor_m_s
    return min(ratio, 1.0)


def tube_settler_area(flow_m3h, tube_length_m=1.2, angle_deg=60,
                      tube_dia_m=0.05):
    # effective settling area with inclined tubes
    # A_eff = Q / (v_s * (sin(theta) + L*cos(theta)/d))
    # simplified: required projected area
    theta = math.radians(angle_deg)
    projected_factor = math.sin(theta) + tube_length_m * math.cos(theta) / tube_dia_m
    # this gives an enhancement factor vs conventional
    effective_area = flow_m3h / (OVERFLOW_RATE_TUBE_SETTLER * projected_factor / projected_factor)
    # ... that simplifies to just using the tube settler overflow rate
    return flow_m3h / OVERFLOW_RATE_TUBE_SETTLER


def run_sedimentation(sample, clarifier_area_m2, depth_m, flow_rate_m3h):
    validate_sample(sample)
    validate_positive(clarifier_area_m2, "clarifier_area")
    validate_positive(depth_m, "depth")
    validate_positive(flow_rate_m3h, "flow_rate")

    vor = overflow_rate(flow_rate_m3h, clarifier_area_m2)

    if vor > OVERFLOW_RATE_CONVENTIONAL * 1.5:
        raise HydraulicError(
            f"Overflow rate {vor:.2f} m3/m2/h exceeds 1.5x conventional limit"
        )

    vol = clarifier_area_m2 * depth_m
    det_min = detention_time(vol, flow_rate_m3h)

    # turbidity removal model: empirical curve
    # higher detention + lower overflow rate = better removal
    # typical sed basin removes 60-85% of turbidity
    base_removal = 0.65
    # bonus for low overflow rate
    if vor < 1.0:
        base_removal += 0.10
    elif vor > 2.0:
        base_removal -= 0.10

    # detention time bonus
    if det_min > 120:
        base_removal += 0.05
    elif det_min < 60:
        base_removal -= 0.08

    base_removal = min(max(base_removal, 0.3), 0.90)
    out_turb = sample.turbidity * (1 - base_removal)

    outlet = sample.copy(turbidity=round(out_turb, 2))

    return TreatmentResult(
        stage=TreatmentStage.SEDIMENTATION,
        inlet=sample,
        outlet=outlet,
        detention_time_min=round(det_min, 1),
        notes=f"VOR={vor:.2f} m3/m2/h, removal={base_removal*100:.0f}%",
    )
