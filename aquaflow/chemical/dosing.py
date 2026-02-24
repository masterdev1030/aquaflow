from aquaflow.utils.validators import validate_positive


def feed_rate(dose_mg_l, flow_m3h, solution_pct=100):
    """Chemical feed rate in kg/h.
    dose_mg_l: target dose in mg/L
    flow_m3h: plant flow in m3/h
    solution_pct: concentration of feed solution (100 = dry chemical)
    """
    validate_positive(dose_mg_l, "dose")
    validate_positive(flow_m3h, "flow")

    dry_kg_h = dose_mg_l * flow_m3h / 1000
    if solution_pct >= 100:
        return round(dry_kg_h, 4)
    return round(dry_kg_h / (solution_pct / 100), 4)


def feed_rate_ml_min(dose_mg_l, flow_m3h, solution_mg_l):
    """Liquid feed rate when solution concentration is known in mg/L."""
    if solution_mg_l <= 0:
        raise ValueError("solution concentration must be positive")
    total_mg_h = dose_mg_l * flow_m3h * 1e6 / 1e6  # simplifies to dose*flow*1000 L
    total_mg_h = dose_mg_l * flow_m3h * 1000
    ml_h = total_mg_h / solution_mg_l * 1000
    return round(ml_h / 60, 2)


def prepare_solution(chemical_name, target_conc_mg_l, volume_liters):
    """How much dry chemical to dissolve."""
    validate_positive(target_conc_mg_l, "concentration")
    validate_positive(volume_liters, "volume")

    mass_mg = target_conc_mg_l * volume_liters
    mass_g = mass_mg / 1000
    mass_kg = mass_g / 1000

    return {
        "chemical": chemical_name,
        "mass_grams": round(mass_g, 2),
        "mass_kg": round(mass_kg, 4),
        "volume_liters": volume_liters,
        "concentration_mg_l": target_conc_mg_l,
    }


def dilution_volume(c1, v1, c2):
    """C1*V1 = C2*V2 => V2 = C1*V1/C2"""
    validate_positive(c1, "c1")
    validate_positive(v1, "v1")
    validate_positive(c2, "c2")

    if c2 > c1:
        raise ValueError("Target concentration cannot exceed source")

    v2 = c1 * v1 / c2
    water_to_add = v2 - v1

    return {
        "final_volume": round(v2, 3),
        "water_to_add": round(water_to_add, 3),
        "dilution_ratio": round(v2 / v1, 2),
    }


def solution_strength_pct(mass_kg, volume_liters):
    # weight/volume percent
    mass_g = mass_kg * 1000
    return round(mass_g / (volume_liters * 10), 2)  # g per 100 mL = %
