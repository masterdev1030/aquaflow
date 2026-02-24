from aquaflow.core.constants import (
    WHO_PH_MIN, WHO_PH_MAX, WHO_TURBIDITY, WHO_CHLORINE_RESIDUAL_MIN,
    WHO_CHLORINE_RESIDUAL_MAX, WHO_FLUORIDE, WHO_IRON, WHO_MANGANESE,
    WHO_TDS, WHO_HARDNESS, WHO_COLOR,
)

EPA_LIMITS = {
    "ph": (6.5, 8.5),
    "turbidity": (None, 1.0),
    "chlorine_residual": (0.2, 4.0),
    "fluoride": (None, 4.0),
    "iron": (None, 0.3),
    "manganese": (None, 0.05),
    "tds": (None, 500),
    "color": (None, 15),
    "nitrate": (None, 10.0),
    "coliform_total": (None, 0),
    "ecoli": (None, 0),
    "hardness": (None, 500),
}

WHO_LIMITS = {
    "ph": (WHO_PH_MIN, WHO_PH_MAX),
    "turbidity": (None, WHO_TURBIDITY),
    "chlorine_residual": (WHO_CHLORINE_RESIDUAL_MIN, WHO_CHLORINE_RESIDUAL_MAX),
    "fluoride": (None, WHO_FLUORIDE),
    "iron": (None, WHO_IRON),
    "manganese": (None, WHO_MANGANESE),
    "tds": (None, WHO_TDS),
    "color": (None, WHO_COLOR),
    "nitrate": (None, 50.0),  # WHO uses 50 mg/L NO3
    "coliform_total": (None, 0),
    "ecoli": (None, 0),
    "hardness": (None, WHO_HARDNESS),
}

_STANDARDS = {"EPA": EPA_LIMITS, "WHO": WHO_LIMITS}


def check_compliance(sample, standard="EPA"):
    limits = _STANDARDS.get(standard.upper())
    if limits is None:
        raise ValueError(f"Unknown standard: {standard}. Use EPA or WHO")

    violations = []
    for param, (lo, hi) in limits.items():
        val = getattr(sample, param, None)
        if val is None:
            continue

        if lo is not None and val < lo:
            violations.append({
                "parameter": param,
                "value": val,
                "limit": lo,
                "type": "below_minimum",
                "standard": standard,
                "message": f"{param}={val} below minimum {lo}",
            })
        if hi is not None and val > hi:
            violations.append({
                "parameter": param,
                "value": val,
                "limit": hi,
                "type": "above_maximum",
                "standard": standard,
                "message": f"{param}={val} exceeds limit {hi}",
            })

    return violations


def is_compliant(sample, standard="EPA") -> bool:
    return len(check_compliance(sample, standard)) == 0


def generate_violation_report(violations):
    if not violations:
        return {"status": "compliant", "violations": [], "summary": "All parameters within limits"}

    critical = [v for v in violations if v["parameter"] in ("coliform_total", "ecoli", "turbidity")]
    non_critical = [v for v in violations if v not in critical]

    lines = [f"VIOLATION REPORT — {len(violations)} parameter(s) out of compliance"]
    lines.append("")

    if critical:
        lines.append("=== CRITICAL ===")
        for v in critical:
            lines.append(f"  {v['parameter']}: {v['value']} ({v['type']}, limit: {v['limit']})")
    if non_critical:
        lines.append("=== NON-CRITICAL ===")
        for v in non_critical:
            lines.append(f"  {v['parameter']}: {v['value']} ({v['type']}, limit: {v['limit']})")

    return {
        "status": "non_compliant",
        "total_violations": len(violations),
        "critical_count": len(critical),
        "violations": violations,
        "report_text": "\n".join(lines),
    }
