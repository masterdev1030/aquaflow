import math

from aquaflow.core.enums import TreatmentStage, FilterMedia
from aquaflow.core.models import TreatmentResult
from aquaflow.core.constants import (
    WATER_DENSITY, GRAVITY, KINEMATIC_VISCOSITY_20C,
    RAPID_GRAVITY_FILTER_RATE_MIN, RAPID_GRAVITY_FILTER_RATE_MAX,
)
from aquaflow.core.exceptions import HydraulicError
from aquaflow.utils.validators import validate_sample, validate_positive
from aquaflow.utils.math_helpers import clamp


MEDIA_DEFAULTS = {
    FilterMedia.SAND: {"grain_mm": 0.5, "porosity": 0.42, "depth_m": 0.6},
    FilterMedia.ANTHRACITE: {"grain_mm": 1.2, "porosity": 0.50, "depth_m": 0.45},
    FilterMedia.GAC: {"grain_mm": 1.0, "porosity": 0.48, "depth_m": 0.5},
    FilterMedia.DUAL_MEDIA: {"grain_mm": 0.7, "porosity": 0.45, "depth_m": 0.9},
}


def kozeny_carman_headloss(depth_m, velocity_m_s, grain_size_m, porosity, temp_c=20):
    """Kozeny-Carman equation for clean bed headloss.
    h = (180 * mu * v * L * (1-e)^2) / (rho * g * d^2 * e^3)
    """
    nu = 1.787e-6 * math.exp(-0.0268 * temp_c)
    mu = WATER_DENSITY * nu

    e = porosity
    d = grain_size_m
    h = (180 * mu * velocity_m_s * depth_m * (1 - e)**2) / (
        WATER_DENSITY * GRAVITY * d**2 * e**3
    )
    return h  # meters


def ergun_headloss(depth_m, velocity_m_s, grain_size_m, porosity, temp_c=20):
    """Ergun equation — extends Kozeny-Carman into turbulent regime.
    Adds inertial term for higher flow rates.
    """
    nu = 1.787e-6 * math.exp(-0.0268 * temp_c)
    mu = WATER_DENSITY * nu
    e = porosity
    d = grain_size_m

    # viscous term
    term1 = 150 * mu * velocity_m_s * (1 - e)**2 / (WATER_DENSITY * GRAVITY * d**2 * e**3)
    # inertial term
    term2 = 1.75 * velocity_m_s**2 * (1 - e) / (GRAVITY * d * e**3)

    return (term1 + term2) * depth_m


def filter_loading_rate(flow_m3h, area_m2, num_filters=1):
    validate_positive(flow_m3h, "flow")
    validate_positive(area_m2, "filter_area")
    rate = flow_m3h / (area_m2 * num_filters)
    return rate


def check_loading_rate(flow_m3h, area_m2, num_filters):
    rate = filter_loading_rate(flow_m3h, area_m2, num_filters)
    return {
        "loading_rate": round(rate, 2),
        "min_limit": RAPID_GRAVITY_FILTER_RATE_MIN,
        "max_limit": RAPID_GRAVITY_FILTER_RATE_MAX,
        "acceptable": RAPID_GRAVITY_FILTER_RATE_MIN <= rate <= RAPID_GRAVITY_FILTER_RATE_MAX,
    }


def backwash_rate(grain_size_mm, target_expansion_pct=30):
    # empirical: v_bw ≈ 10-15 * d60 (mm) for 30% expansion
    d = grain_size_mm
    v_bw = 12 * d * (1 + target_expansion_pct / 100)  # m/h roughly
    return round(v_bw, 1)


def backwash_volume(filter_area_m2, bw_rate_m3_m2_h, duration_min=15):
    return filter_area_m2 * bw_rate_m3_m2_h * duration_min / 60


def filter_run_time(headloss_available_m, clean_headloss_m, loading_rate, inlet_turbidity):
    """Estimate filter run time before headloss limit is reached.
    Clogging rate roughly proportional to loading rate and inlet turbidity.
    """
    headloss_margin = headloss_available_m - clean_headloss_m
    if headloss_margin <= 0:
        return 0.0

    # empirical clogging rate: dh/dt ≈ k * v * C_in
    # k ~ 0.001 for sand, typical units
    k = 0.0008
    clog_rate = k * loading_rate * max(inlet_turbidity, 0.1)  # m/h

    if clog_rate <= 0:
        return float('inf')

    run_hours = headloss_margin / clog_rate
    return round(run_hours, 1)


def run_filtration(sample, filter_area_m2, flow_rate_m3h, num_filters=4,
                   media=FilterMedia.DUAL_MEDIA):
    validate_sample(sample)
    validate_positive(filter_area_m2, "filter_area")
    validate_positive(flow_rate_m3h, "flow_rate")

    rate = filter_loading_rate(flow_rate_m3h, filter_area_m2, num_filters)
    if rate > RAPID_GRAVITY_FILTER_RATE_MAX * 1.2:
        raise HydraulicError(f"Filter loading {rate:.1f} m/h exceeds max")

    props = MEDIA_DEFAULTS.get(media, MEDIA_DEFAULTS[FilterMedia.SAND])
    grain_m = props["grain_mm"] / 1000
    velocity_m_s = rate / 3600

    hl = kozeny_carman_headloss(
        props["depth_m"], velocity_m_s, grain_m, props["porosity"], sample.temperature
    )

    # filtration removes most remaining turbidity
    # target < 0.3 NTU for good plants, < 1.0 for acceptable
    if sample.turbidity <= 2.0:
        removal = 0.85
    elif sample.turbidity <= 10:
        removal = 0.80 + 0.03 * (10 - sample.turbidity) / 8
    else:
        removal = 0.70  # overloaded filter, poor performance

    # TODO: add filter breakthrough model for long run times
    out_turb = max(sample.turbidity * (1 - removal), 0.05)

    outlet = sample.copy(turbidity=round(out_turb, 3))

    run_hrs = filter_run_time(2.5, hl, rate, sample.turbidity)

    return TreatmentResult(
        stage=TreatmentStage.FILTRATION,
        inlet=sample,
        outlet=outlet,
        notes=f"HL={hl:.3f}m, rate={rate:.1f}m/h, run={run_hrs}h, media={media.value}",
    )
