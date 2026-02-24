"""
Check a batch of finished water samples against EPA standards.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from aquaflow.core.models import WaterSample
from aquaflow.core.enums import WaterSource
from aquaflow.quality.compliance import check_compliance, is_compliant
from aquaflow.quality.analyzer import calculate_wqi


samples = [
    WaterSample(
        timestamp=datetime(2025, 7, 1, 6, 0), source=WaterSource.LAKE,
        ph=7.2, turbidity=0.15, temperature=18.0,
        chlorine_residual=0.6, fluoride=0.7, iron=0.05,
        manganese=0.01, tds=210, coliform_total=0, ecoli=0,
    ),
    WaterSample(
        timestamp=datetime(2025, 7, 1, 12, 0), source=WaterSource.LAKE,
        ph=7.4, turbidity=0.22, temperature=19.0,
        chlorine_residual=0.45, fluoride=0.65, iron=0.08,
        manganese=0.02, tds=215, coliform_total=0, ecoli=0,
    ),
    WaterSample(
        timestamp=datetime(2025, 7, 1, 18, 0), source=WaterSource.LAKE,
        ph=6.3, turbidity=1.8, temperature=20.0,
        chlorine_residual=0.15, fluoride=0.7, iron=0.5,
        manganese=0.12, tds=410, coliform_total=3, ecoli=0,
    ),
]


def main():
    print("EPA Compliance Check — July 1st Samples")
    print("=" * 50)

    for i, s in enumerate(samples, 1):
        print(f"\nSample #{i} ({s.timestamp.strftime('%H:%M')})")
        wqi = calculate_wqi(s)
        print(f"  WQI Score: {wqi:.0f}/100")

        violations = check_compliance(s, "EPA")
        if violations:
            print(f"  VIOLATIONS ({len(violations)}):")
            for v in violations:
                print(f"    {v['parameter']}: {v['value']} (limit: {v['limit']})")
        else:
            print("  Status: COMPLIANT")

    total = len(samples)
    passing = sum(1 for s in samples if is_compliant(s, "EPA"))
    print(f"\n--- Summary: {passing}/{total} samples compliant ---")


if __name__ == "__main__":
    main()
