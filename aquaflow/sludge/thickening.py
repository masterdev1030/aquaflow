from aquaflow.core.constants import WATER_DENSITY


def thickener_area(sludge_flow_m3h, solids_loading_rate=4.0):
    """Required thickener surface area. Typical SLR: 2-8 kg/m2/h for WTP sludge."""
    return sludge_flow_m3h / solids_loading_rate


def thickened_volume(initial_volume_m3, initial_solids_pct, final_solids_pct):
    """Mass balance: V1 * C1 = V2 * C2"""
    if final_solids_pct <= 0:
        raise ValueError("Final solids must be > 0")
    return initial_volume_m3 * initial_solids_pct / final_solids_pct


def polymer_dose_for_thickening(initial_solids_pct, target_solids_pct):
    """Rough estimate of polymer dose (kg/tonne dry solids).
    Higher concentration jumps need more polymer.
    """
    ratio = target_solids_pct / max(initial_solids_pct, 0.1)
    if ratio <= 1:
        return 0.0
    # typical range 2-6 kg/t, scales roughly with concentration ratio
    base_dose = 2.0
    return base_dose * ratio


def thickener_overflow_rate(flow_m3h, area_m2):
    if area_m2 <= 0:
        raise ValueError("Area must be positive")
    return flow_m3h / area_m2
