import math
from aquaflow.core.exceptions import HydraulicError


def pipe_velocity(flow_m3h, diameter_m):
    """v = Q / A, flow in m3/h, returns m/s."""
    if diameter_m <= 0:
        raise HydraulicError("Diameter must be positive")
    area = math.pi * (diameter_m / 2) ** 2
    flow_m3s = flow_m3h / 3600
    return flow_m3s / area


def flow_from_velocity(velocity_ms, diameter_m):
    area = math.pi * (diameter_m / 2) ** 2
    return velocity_ms * area * 3600  # m3/h


def channel_flow_velocity(flow_m3h, width_m, depth_m):
    if width_m <= 0 or depth_m <= 0:
        raise HydraulicError("Channel dimensions must be positive")
    area = width_m * depth_m
    return (flow_m3h / 3600) / area


def continuity_check(flows_in, flows_out, tolerance=0.01):
    total_in = sum(flows_in)
    total_out = sum(flows_out)
    if total_in == 0:
        raise HydraulicError("Total inflow is zero")
    diff = abs(total_in - total_out) / total_in
    return {
        "balanced": diff <= tolerance,
        "total_in": total_in,
        "total_out": total_out,
        "difference_pct": round(diff * 100, 3),
    }
