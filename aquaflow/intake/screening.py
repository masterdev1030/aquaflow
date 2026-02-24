import math

from aquaflow.core.constants import WATER_DENSITY, GRAVITY
from aquaflow.utils.validators import validate_positive


def bar_screen_headloss(approach_velocity, bar_width_m, bar_spacing_m,
                        angle_deg=60, clog_factor=1.0):
    """Kirschmer's equation for bar screen headloss.
    h = beta * (w/b)^(4/3) * (v^2/2g) * sin(theta)
    beta depends on bar shape (2.42 for sharp-edged rectangular)
    """
    validate_positive(approach_velocity, "velocity")
    validate_positive(bar_width_m, "bar_width")
    validate_positive(bar_spacing_m, "bar_spacing")

    beta = 2.42  # rectangular bars
    theta = math.radians(angle_deg)

    h = beta * (bar_width_m / bar_spacing_m) ** (4 / 3) * \
        (approach_velocity ** 2 / (2 * GRAVITY)) * math.sin(theta)

    # clogging increases headloss
    h *= (1 + clog_factor)
    return round(h, 4)


def screen_sizing(flow_rate_m3h, max_velocity=0.9, bar_width=0.01,
                  bar_spacing=0.025):
    """Calculate required screen dimensions."""
    validate_positive(flow_rate_m3h, "flow_rate")

    flow_m3s = flow_rate_m3h / 3600

    # net open area ratio
    open_ratio = bar_spacing / (bar_width + bar_spacing)

    # gross area needed
    gross_area = flow_m3s / (max_velocity * open_ratio)

    # assume width = 2 * depth for channel
    width = (2 * gross_area) ** 0.5
    depth = width / 2

    hl = bar_screen_headloss(max_velocity, bar_width, bar_spacing)

    return {
        "gross_area_m2": round(gross_area, 3),
        "channel_width_m": round(width, 3),
        "channel_depth_m": round(depth, 3),
        "open_ratio": round(open_ratio, 3),
        "headloss_m": round(hl, 4),
        "num_bars": int(width / (bar_width + bar_spacing)),
    }


def traveling_screen_area(flow_rate_m3h, mesh_velocity=0.3, submergence_pct=70):
    """Sizing for a traveling band screen."""
    flow_m3s = flow_rate_m3h / 3600
    submergence = submergence_pct / 100
    area = flow_m3s / (mesh_velocity * submergence)
    return round(area, 3)
