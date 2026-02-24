import math
from aquaflow.core.constants import HAZEN_WILLIAMS_C, KINEMATIC_VISCOSITY_20C
from aquaflow.core.exceptions import HydraulicError
from aquaflow.utils.math_helpers import reynolds_number


def hazen_williams(flow_m3h, diameter_m, length_m, C=None, pipe_material="pvc"):
    """Head loss via Hazen-Williams. Returns meters of head loss.
    hf = 10.67 * L * Q^1.852 / (C^1.852 * D^4.87)
    Q in m3/s, D in m
    """
    if C is None:
        C = HAZEN_WILLIAMS_C.get(pipe_material)
        if C is None:
            raise HydraulicError(f"Unknown pipe material: {pipe_material}")

    Q = flow_m3h / 3600
    hf = 10.67 * length_m * (Q ** 1.852) / (C ** 1.852 * diameter_m ** 4.87)
    return hf


def darcy_weisbach(flow_m3h, diameter_m, length_m, roughness_m=0.00015, temp_c=20):
    """hf = f * (L/D) * (v^2 / 2g), friction factor from Swamee-Jain."""
    Q = flow_m3h / 3600
    area = math.pi * (diameter_m / 2) ** 2
    v = Q / area

    # kinematic viscosity varies with temp but we'll approximate
    nu = KINEMATIC_VISCOSITY_20C * (20 / max(temp_c, 1)) ** 0.5  # rough approx
    Re = reynolds_number(v, diameter_m, nu)

    if Re < 1:
        return 0.0

    if Re < 2300:
        f = 64 / Re
    else:
        # Swamee-Jain explicit approximation of Colebrook-White
        e_D = roughness_m / diameter_m
        f = 0.25 / (math.log10(e_D / 3.7 + 5.74 / Re ** 0.9)) ** 2

    g = 9.81
    hf = f * (length_m / diameter_m) * (v ** 2) / (2 * g)
    return hf


def minor_losses(velocity_ms, K_values):
    # hm = sum(K) * v^2 / 2g
    g = 9.81
    K_total = sum(K_values)
    return K_total * velocity_ms ** 2 / (2 * g)


def total_dynamic_head(static_head, friction_loss, minor_loss=0):
    return static_head + friction_loss + minor_loss
