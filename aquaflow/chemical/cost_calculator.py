from aquaflow.utils.validators import validate_positive
from aquaflow.chemical.dosing import feed_rate


def daily_chemical_cost(dose_mg_l, flow_m3h, unit_cost_per_kg, hours=24):
    """Cost of chemical per day."""
    validate_positive(dose_mg_l, "dose")
    validate_positive(flow_m3h, "flow")
    validate_positive(unit_cost_per_kg, "unit_cost")

    kg_h = feed_rate(dose_mg_l, flow_m3h)
    return round(kg_h * hours * unit_cost_per_kg, 2)


def monthly_cost(dose_mg_l, flow_m3h, unit_cost_per_kg, days=30):
    daily = daily_chemical_cost(dose_mg_l, flow_m3h, unit_cost_per_kg)
    return round(daily * days, 2)


def cost_per_m3(dose_mg_l, unit_cost_per_kg, solution_pct=100):
    """Cost to treat one cubic meter of water."""
    validate_positive(dose_mg_l, "dose")
    validate_positive(unit_cost_per_kg, "unit_cost")

    # kg chemical per m3
    kg_per_m3 = dose_mg_l / 1e6 * 1000  # mg/L -> kg/m3
    if solution_pct < 100:
        kg_per_m3 /= (solution_pct / 100)

    return round(kg_per_m3 * unit_cost_per_kg, 6)


def annual_chemical_volume(dose_mg_l, flow_m3h):
    """Tonnes of chemical consumed per year."""
    kg_h = feed_rate(dose_mg_l, flow_m3h)
    tonnes_year = kg_h * 8760 / 1000
    return round(tonnes_year, 2)


def compare_chemicals(sample, chemicals_with_costs):
    """Compare different coagulants/chemicals on cost basis.
    chemicals_with_costs: list of dicts with keys:
      chemical, dose_mg_l, unit_cost_per_kg, solution_pct (optional)
    """
    from aquaflow.chemical.jar_test import simulate_jar_test, find_optimal_dose

    results = []
    for entry in chemicals_with_costs:
        chem = entry["chemical"]
        dose = entry["dose_mg_l"]
        cost_kg = entry["unit_cost_per_kg"]
        sol_pct = entry.get("solution_pct", 100)

        cpm3 = cost_per_m3(dose, cost_kg, sol_pct)

        # run jar test sim to get expected performance
        jar = simulate_jar_test(sample, chem, [dose])
        perf = jar[0] if jar else None

        results.append({
            "chemical": chem.value,
            "dose_mg_l": dose,
            "cost_per_m3": cpm3,
            "daily_cost_1000m3h": round(daily_chemical_cost(dose, 1000, cost_kg), 2),
            "expected_removal_pct": perf.removal_pct if perf else None,
            "expected_turbidity": perf.turbidity_out if perf else None,
        })

    results.sort(key=lambda r: r["cost_per_m3"])
    return results
