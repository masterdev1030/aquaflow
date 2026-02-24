"""
Run a complete treatment train simulation on sample raw water.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from aquaflow.core.models import WaterSample, PlantConfig
from aquaflow.core.enums import WaterSource, TreatmentStage
from aquaflow.treatment.coagulation import calculate_alum_dose, run_coagulation
from aquaflow.treatment.flocculation import run_flocculation
from aquaflow.treatment.sedimentation import run_sedimentation
from aquaflow.treatment.filtration import run_filtration
from aquaflow.treatment.disinfection import run_disinfection
from aquaflow.core.enums import DisinfectionMethod
from aquaflow.treatment.ph_adjustment import run_ph_adjustment
from aquaflow.treatment.fluoridation import run_fluoridation
from aquaflow.quality.compliance import check_compliance, is_compliant


def main():
    raw = WaterSample(
        timestamp=datetime.now(),
        source=WaterSource.RIVER,
        ph=7.1,
        turbidity=65.0,
        temperature=16.0,
        alkalinity=95.0,
        hardness=140.0,
        tds=320.0,
        iron=0.4,
        manganese=0.08,
        color=25,
        coliform_total=2400,
        ecoli=180,
        toc=4.5,
    )

    plant = PlantConfig(
        name="Cedar Creek WTP",
        capacity_m3_per_day=50000,
        stages=[
            TreatmentStage.COAGULATION,
            TreatmentStage.FLOCCULATION,
            TreatmentStage.SEDIMENTATION,
            TreatmentStage.FILTRATION,
            TreatmentStage.DISINFECTION,
            TreatmentStage.PH_ADJUSTMENT,
            TreatmentStage.FLUORIDATION,
        ],
        num_filters=6,
        num_clarifiers=4,
        filter_area_m2=30.0,
        clarifier_area_m2=350.0,
    )

    flow = plant.capacity_m3_per_h
    print(f"=== {plant.name} ===")
    print(f"Capacity: {plant.capacity_m3_per_day} m3/day ({flow:.0f} m3/h)")
    print(f"Raw water: turbidity={raw.turbidity} NTU, pH={raw.ph}, temp={raw.temperature}C")
    print()

    dose = calculate_alum_dose(raw)
    print(f"Recommended alum dose: {dose:.1f} mg/L")

    water = raw
    results = []

    # coagulation
    r = run_coagulation(water, dose, flow)
    results.append(r)
    water = r.outlet
    print(f"After coagulation: turbidity={water.turbidity:.1f} NTU, pH={water.ph:.2f}")

    # flocculation
    r = run_flocculation(water, detention_min=20, G_values=[60, 40, 20])
    results.append(r)
    water = r.outlet
    print(f"After flocculation: turbidity={water.turbidity:.1f} NTU")

    # sedimentation
    total_clarifier_area = plant.clarifier_area_m2 * plant.num_clarifiers
    r = run_sedimentation(water, total_clarifier_area, depth_m=4.0, flow_rate_m3h=flow)
    results.append(r)
    water = r.outlet
    print(f"After sedimentation: turbidity={water.turbidity:.1f} NTU")

    # filtration
    r = run_filtration(water, plant.filter_area_m2, flow, num_filters=plant.num_filters)
    results.append(r)
    water = r.outlet
    print(f"After filtration: turbidity={water.turbidity:.2f} NTU")

    # disinfection
    r = run_disinfection(water, DisinfectionMethod.CHLORINE_GAS, dose=3.0, contact_time_min=30)
    results.append(r)
    water = r.outlet
    print(f"After disinfection: Cl2 residual={water.chlorine_residual:.2f} mg/L")

    # pH adjustment
    r = run_ph_adjustment(water, target_ph=7.2)
    results.append(r)
    water = r.outlet
    print(f"After pH adjust: pH={water.ph:.2f}")

    # fluoridation
    r = run_fluoridation(water, target_fluoride=0.7, flow_rate_m3h=flow)
    results.append(r)
    water = r.outlet
    print(f"After fluoridation: F={water.fluoride:.2f} mg/L")

    print()
    print("--- Final Water Quality ---")
    print(f"pH: {water.ph:.2f}")
    print(f"Turbidity: {water.turbidity:.3f} NTU")
    print(f"Chlorine residual: {water.chlorine_residual:.2f} mg/L")
    print(f"Fluoride: {water.fluoride:.2f} mg/L")
    print(f"Potable: {water.is_potable}")

    violations = check_compliance(water, "EPA")
    if violations:
        print(f"\nCompliance violations ({len(violations)}):")
        for v in violations:
            print(f"  - {v['parameter']}: {v['value']} (limit: {v['limit']})")
    else:
        print("\nAll EPA compliance checks PASSED")

    total_energy = sum(r.energy_kwh for r in results)
    print(f"\nTotal energy estimate: {total_energy:.1f} kWh")


if __name__ == "__main__":
    main()
