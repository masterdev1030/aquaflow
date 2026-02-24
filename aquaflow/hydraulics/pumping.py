import math
from aquaflow.core.constants import WATER_DENSITY, GRAVITY
from aquaflow.utils.math_helpers import interpolate_linear


def pump_power(flow_m3h, head_m, efficiency=0.75):
    """Brake power in kW. P = rho * g * Q * H / (1000 * eta)"""
    Q = flow_m3h / 3600
    return WATER_DENSITY * GRAVITY * Q * head_m / (1000 * efficiency)


def specific_speed(rpm, flow_m3h, head_m):
    """Ns = N * sqrt(Q) / H^0.75, Q in m3/s"""
    Q = flow_m3h / 3600
    if head_m <= 0:
        return 0
    return rpm * math.sqrt(Q) / head_m ** 0.75


def pump_operating_point(pump_curve_points, system_curve_points):
    """Find intersection of pump curve and system curve.
    Each curve is list of (flow, head) tuples sorted by flow.
    """
    pump_flows = [p[0] for p in pump_curve_points]
    pump_heads = [p[1] for p in pump_curve_points]
    sys_flows = [p[0] for p in system_curve_points]
    sys_heads = [p[1] for p in system_curve_points]

    # evaluate both curves at common flow points, find where they cross
    min_flow = max(pump_flows[0], sys_flows[0])
    max_flow = min(pump_flows[-1], sys_flows[-1])

    if min_flow >= max_flow:
        return None

    # sample at intervals
    n_pts = 100
    step = (max_flow - min_flow) / n_pts
    prev_diff = None
    for i in range(n_pts + 1):
        q = min_flow + i * step
        h_pump = interpolate_linear(q, pump_flows, pump_heads)
        h_sys = interpolate_linear(q, sys_flows, sys_heads)
        diff = h_pump - h_sys

        if prev_diff is not None and prev_diff * diff <= 0:
            # crossed — interpolate between this step and previous
            q_prev = q - step
            frac = abs(prev_diff) / (abs(prev_diff) + abs(diff)) if (abs(prev_diff) + abs(diff)) > 0 else 0.5
            q_op = q_prev + frac * step
            h_op = interpolate_linear(q_op, pump_flows, pump_heads)
            return {"flow_m3h": round(q_op, 3), "head_m": round(h_op, 3)}

        prev_diff = diff

    return None  # no intersection found


def annual_pump_energy(power_kw, hours_per_day=24):
    return power_kw * hours_per_day * 365


def pump_cost(energy_kwh, rate_per_kwh=0.10):
    return energy_kwh * rate_per_kwh
