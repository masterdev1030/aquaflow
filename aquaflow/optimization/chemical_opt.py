from aquaflow.core.enums import ChemicalType
from aquaflow.core.constants import CT_GIARDIA_3LOG
from aquaflow.utils.math_helpers import interpolate_linear


def optimize_coagulant_dose(jar_test_results, cost_per_kg):
    """
    jar_test_results: list of dicts with 'dose_mg_l' and 'turbidity_out'
    Finds cheapest dose meeting turbidity target of 1.0 NTU.
    """
    target = 1.0
    passing = [r for r in jar_test_results if r["turbidity_out"] <= target]
    if not passing:
        # nothing meets target, return the best we have
        best = min(jar_test_results, key=lambda r: r["turbidity_out"])
        return {
            "dose_mg_l": best["dose_mg_l"],
            "turbidity_out": best["turbidity_out"],
            "meets_target": False,
            "cost_per_m3": best["dose_mg_l"] * cost_per_kg / 1e6 * 1000,
        }

    # cost = dose * flow, pick lowest dose that passes
    best = min(passing, key=lambda r: r["dose_mg_l"])
    cost_m3 = best["dose_mg_l"] / 1000 * cost_per_kg  # mg/L -> g/m3 -> kg/m3
    return {
        "dose_mg_l": best["dose_mg_l"],
        "turbidity_out": best["turbidity_out"],
        "meets_target": True,
        "cost_per_m3": round(cost_m3, 4),
    }


def ph_adjustment_cheapest(current_ph, target_ph, available_chemicals):
    """
    available_chemicals: list of dicts with 'name', 'cost_per_kg', 'strength'
    strength = pH units change per mg/L (simplified)
    """
    if abs(current_ph - target_ph) < 0.05:
        return None

    results = []
    delta = target_ph - current_ph
    for chem in available_chemicals:
        if delta > 0 and chem.get("raises_ph", True):
            dose = abs(delta) / chem["strength"]
            cost = dose / 1000 * chem["cost_per_kg"]
            results.append({"chemical": chem["name"], "dose_mg_l": round(dose, 2), "cost_per_m3": round(cost, 4)})
        elif delta < 0 and not chem.get("raises_ph", True):
            dose = abs(delta) / chem["strength"]
            cost = dose / 1000 * chem["cost_per_kg"]
            results.append({"chemical": chem["name"], "dose_mg_l": round(dose, 2), "cost_per_m3": round(cost, 4)})

    if not results:
        return None
    return min(results, key=lambda r: r["cost_per_m3"])


def minimize_chlorine_use(demand, target_ct, contact_time, cost_per_kg):
    # CT = C * T, where C is residual (applied - demand) and T is contact time
    # C_residual = target_ct / contact_time
    # C_applied = C_residual + demand
    required_residual = target_ct / contact_time
    applied_dose = required_residual + demand

    cost_m3 = applied_dose / 1000 * cost_per_kg

    return {
        "applied_dose_mg_l": round(applied_dose, 3),
        "residual_mg_l": round(required_residual, 3),
        "ct_achieved": round(required_residual * contact_time, 1),
        "cost_per_m3": round(cost_m3, 5),
    }


def seasonal_dose_schedule(monthly_water_quality, chemical):
    """
    monthly_water_quality: list of 12 dicts with 'month', 'turbidity', 'temperature', etc.
    Returns suggested dose adjustments by month.
    """
    schedule = []
    turbidities = [m["turbidity"] for m in monthly_water_quality]
    avg_turb = sum(turbidities) / len(turbidities)

    for month_data in monthly_water_quality:
        ratio = month_data["turbidity"] / avg_turb if avg_turb > 0 else 1.0
        # base dose scales roughly with sqrt of turbidity ratio for coagulants
        dose_factor = ratio ** 0.5

        entry = {
            "month": month_data["month"],
            "turbidity": month_data["turbidity"],
            "dose_factor": round(dose_factor, 2),
        }

        # adjust CT target by temperature if chlorine
        if chemical in (ChemicalType.CHLORINE, ChemicalType.SODIUM_HYPOCHLORITE):
            temp = month_data.get("temperature", 20)
            temps = sorted(CT_GIARDIA_3LOG.keys())
            cts = [CT_GIARDIA_3LOG[t] for t in temps]
            entry["ct_requirement"] = interpolate_linear(temp, temps, cts)

        schedule.append(entry)
    return schedule
