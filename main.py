import argparse
import sys
import json
from datetime import datetime

from aquaflow.core.models import WaterSample, PlantConfig
from aquaflow.core.enums import WaterSource, TreatmentStage, ChemicalType
from config.settings import get_settings
from config.plant_profiles import load_plant_profile


def cmd_analyze(args):
    from aquaflow.utils.file_io import read_json
    from aquaflow.quality.analyzer import analyze_sample, calculate_wqi
    from aquaflow.quality.compliance import check_compliance

    data = read_json(args.input)
    samples_data = data.get("samples", [data])
    if not isinstance(samples_data, list):
        samples_data = [samples_data]

    standard = args.standard or get_settings().get("compliance_standard", "EPA")

    for i, sd in enumerate(samples_data):
        sample = WaterSample(
            timestamp=datetime.fromisoformat(sd.get("date", datetime.now().isoformat())),
            source=WaterSource(data.get("source", "river")),
            ph=sd.get("ph", 7.0),
            turbidity=sd.get("turbidity", 0),
            temperature=sd.get("temperature", 20),
            alkalinity=sd.get("alkalinity", 0),
            hardness=sd.get("hardness", 0),
            tds=sd.get("tds", 0),
            iron=sd.get("iron", 0),
            manganese=sd.get("manganese", 0),
            color=sd.get("color", 0),
            toc=sd.get("toc", 0),
            coliform_total=sd.get("coliform_total", 0),
            ecoli=sd.get("ecoli", 0),
        )

        wqi = calculate_wqi(sample)
        violations = check_compliance(sample, standard)

        print(f"Sample {i + 1}: WQI={wqi:.0f}, "
              f"turbidity={sample.turbidity}, pH={sample.ph}, "
              f"violations={len(violations)}")
        for v in violations:
            print(f"  ! {v['parameter']}: {v['value']} (limit {v['limit']})")


def cmd_treat(args):
    from aquaflow.treatment.coagulation import calculate_alum_dose, run_coagulation
    from aquaflow.treatment.flocculation import run_flocculation
    from aquaflow.treatment.sedimentation import run_sedimentation
    from aquaflow.treatment.filtration import run_filtration
    from aquaflow.treatment.disinfection import run_disinfection

    plant = load_plant_profile(args.profile)
    flow = plant.capacity_m3_per_h

    raw = WaterSample(
        timestamp=datetime.now(), source=WaterSource.RIVER,
        ph=args.ph, turbidity=args.turbidity, temperature=args.temp,
        alkalinity=args.alkalinity, hardness=150, tds=300,
    )

    print(f"Plant: {plant.name}")
    print(f"Raw water: turbidity={raw.turbidity} NTU, pH={raw.ph}")

    dose = calculate_alum_dose(raw)
    print(f"Alum dose: {dose:.1f} mg/L")

    water = raw
    r = run_coagulation(water, dose, flow)
    water = r.outlet
    print(f"Post-coag: {water.turbidity:.1f} NTU")

    r = run_flocculation(water, 20, [50, 30, 15])
    water = r.outlet

    area = plant.clarifier_area_m2 * plant.num_clarifiers
    if area > 0:
        r = run_sedimentation(water, area, 4.0, flow)
        water = r.outlet
        print(f"Post-sed: {water.turbidity:.1f} NTU")

    r = run_filtration(water, plant.filter_area_m2, flow, num_filters=plant.num_filters)
    water = r.outlet
    print(f"Post-filt: {water.turbidity:.3f} NTU")

    from aquaflow.core.enums import DisinfectionMethod
    r = run_disinfection(water, DisinfectionMethod.CHLORINE_GAS, 2.5, 30)
    water = r.outlet
    print(f"Post-disinf: Cl2={water.chlorine_residual:.2f} mg/L")
    print(f"Potable: {water.is_potable}")


def cmd_report(args):
    from aquaflow.reporting.daily_report import DailyReport

    report = DailyReport(
        date=datetime.now().strftime("%Y-%m-%d"),
        plant_name=args.plant_name or get_settings()["plant_name"],
    )
    report.add_production(total_m3=args.production, hours_online=args.hours)
    report.add_energy(total_kwh=args.energy)

    result = report.generate()
    text = report.format_text()
    print(text)

    if args.output:
        from aquaflow.reporting.export import export_report_json
        export_report_json(result, args.output)
        print(f"\nSaved to {args.output}")


def cmd_optimize(args):
    from aquaflow.optimization.energy import vfd_savings_estimate, total_plant_energy

    rated_kw = args.pump_power
    current_flow_pct = args.flow_pct / 100.0

    savings = vfd_savings_estimate(
        current_flow=current_flow_pct * 100,
        rated_flow=100,
        rated_power=rated_kw,
    )
    print(f"Pump rated: {rated_kw} kW at 100% flow")
    print(f"Current operation: {args.flow_pct}% flow")
    print(f"VFD power at current flow: {savings['vfd_power']:.1f} kW")
    print(f"Savings: {savings['savings_kw']:.1f} kW ({savings['savings_pct']:.0f}%)")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="aquaflow",
        description="Water Treatment Plant Monitoring & Optimization",
    )
    sub = parser.add_subparsers(dest="command")

    p_analyze = sub.add_parser("analyze", help="Analyze water quality data")
    p_analyze.add_argument("input", help="JSON file with sample data")
    p_analyze.add_argument("--standard", choices=["EPA", "WHO"], default=None)

    p_treat = sub.add_parser("treat", help="Simulate treatment train")
    p_treat.add_argument("--profile", default="medium_conventional")
    p_treat.add_argument("--turbidity", type=float, default=50.0)
    p_treat.add_argument("--ph", type=float, default=7.2)
    p_treat.add_argument("--temp", type=float, default=18.0)
    p_treat.add_argument("--alkalinity", type=float, default=100.0)

    p_report = sub.add_parser("report", help="Generate operations report")
    p_report.add_argument("--plant-name", default=None)
    p_report.add_argument("--production", type=float, default=48000)
    p_report.add_argument("--hours", type=float, default=23.5)
    p_report.add_argument("--energy", type=float, default=1250)
    p_report.add_argument("--output", default=None)

    p_opt = sub.add_parser("optimize", help="Energy optimization analysis")
    p_opt.add_argument("--pump-power", type=float, default=75, help="Rated pump power kW")
    p_opt.add_argument("--flow-pct", type=float, default=70, help="Current flow as %% of rated")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    commands = {
        "analyze": cmd_analyze,
        "treat": cmd_treat,
        "report": cmd_report,
        "optimize": cmd_optimize,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
