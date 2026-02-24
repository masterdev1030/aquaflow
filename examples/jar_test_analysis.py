"""
Simulate a jar test to find optimal coagulant dose for given raw water.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from aquaflow.core.models import WaterSample
from aquaflow.core.enums import WaterSource, ChemicalType
from aquaflow.chemical.jar_test import simulate_jar_test, find_optimal_dose
from aquaflow.chemical.cost_calculator import daily_chemical_cost


def main():
    raw = WaterSample(
        timestamp=datetime.now(),
        source=WaterSource.RESERVOIR,
        ph=7.5, turbidity=30.0, temperature=14.0,
        alkalinity=110.0, hardness=160.0, tds=280.0,
    )

    doses = [5, 10, 15, 20, 25, 30, 40, 50, 60, 80]

    print("Jar Test Simulation")
    print(f"Raw water: {raw.turbidity} NTU, pH {raw.ph}, alk {raw.alkalinity} mg/L")
    print()

    results = simulate_jar_test(raw, ChemicalType.ALUM, doses)
    print(f"{'Dose (mg/L)':>12} {'Residual NTU':>14} {'Removal %':>10}")
    print("-" * 38)
    for r in results:
        print(f"{r.dose_mg_l:>12.0f} {r.turbidity_out:>14.2f} {r.removal_pct:>10.1f}")

    best = find_optimal_dose(results)
    print(f"\nOptimal dose: {best['optimal_dose']:.1f} mg/L")
    print(f"Turbidity achieved: {best['turbidity_achieved']:.2f} NTU")

    alum_cost_per_kg = 0.35  # USD
    flow_m3d = 20000
    daily_cost = daily_chemical_cost(best['optimal_dose'], flow_m3d, alum_cost_per_kg)
    print(f"Daily alum cost at {flow_m3d} m3/day: ${daily_cost:.2f}")
    print(f"Cost per m3: ${daily_cost / flow_m3d:.4f}")


if __name__ == "__main__":
    main()
