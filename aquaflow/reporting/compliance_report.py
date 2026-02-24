from datetime import datetime

# EPA primary drinking water standards (MCL values)
EPA_LIMITS = {
    'ph': (6.5, 8.5),
    'turbidity': (None, 1.0),
    'chlorine_residual': (0.2, 4.0),
    'fluoride': (None, 4.0),
    'iron': (None, 0.3),
    'manganese': (None, 0.05),
    'tds': (None, 500),
    'color': (None, 15),
    'coliform_total': (None, 0),
    'ecoli': (None, 0),
    'ammonia': (None, 0.5),
    'nitrate': (None, 10),
    'toc': (None, 4.0),
}

# WHO guidelines differ slightly
WHO_LIMITS = {
    'ph': (6.5, 8.5),
    'turbidity': (None, 4.0),  # WHO is more lenient on turbidity
    'chlorine_residual': (0.2, 5.0),
    'fluoride': (None, 1.5),
    'iron': (None, 0.3),
    'manganese': (None, 0.4),
    'tds': (None, 1000),
    'color': (None, 15),
    'coliform_total': (None, 0),
    'ecoli': (None, 0),
    'ammonia': (None, 1.5),
    'nitrate': (None, 50),
    'toc': (None, 5.0),
}

_STANDARDS = {
    'EPA': EPA_LIMITS,
    'WHO': WHO_LIMITS,
}


def generate_compliance_report(samples, standard="EPA"):
    limits = _STANDARDS.get(standard.upper())
    if limits is None:
        raise ValueError(f"Unknown standard: {standard}. Use EPA or WHO.")

    results = {}
    violations = []

    for param, (lo, hi) in limits.items():
        vals = [getattr(s, param, None) for s in samples]
        vals = [v for v in vals if v is not None]
        if not vals:
            continue

        param_violations = 0
        for i, v in enumerate(vals):
            failed = False
            if lo is not None and v < lo:
                failed = True
            if hi is not None and v > hi:
                failed = True
            if failed:
                param_violations += 1
                violations.append({
                    'parameter': param,
                    'value': v,
                    'limit_low': lo,
                    'limit_high': hi,
                    'sample_index': i,
                    'timestamp': samples[i].timestamp.isoformat() if hasattr(samples[i].timestamp, 'isoformat') else None,
                })

        n = len(vals)
        results[param] = {
            'n_samples': n,
            'n_pass': n - param_violations,
            'n_fail': param_violations,
            'pass_rate': round((n - param_violations) / n * 100, 1),
            'status': 'PASS' if param_violations == 0 else 'FAIL',
            'avg': round(sum(vals) / n, 4),
            'max': round(max(vals), 4),
            'limit': (lo, hi),
        }

    total_params = len(results)
    passing_params = sum(1 for r in results.values() if r['status'] == 'PASS')

    return {
        'standard': standard.upper(),
        'generated_at': datetime.now().isoformat(),
        'n_samples': len(samples),
        'parameters': results,
        'violation_count': len(violations),
        'violations': violations,
        'compliance_percentage': round(passing_params / total_params * 100, 1) if total_params else 100.0,
        'overall_status': 'COMPLIANT' if len(violations) == 0 else 'NON-COMPLIANT',
    }


def format_compliance_text(report_dict):
    r = report_dict
    lines = []
    lines.append(f"{'=' * 65}")
    lines.append(f"  REGULATORY COMPLIANCE REPORT")
    lines.append(f"  Standard: {r['standard']}")
    lines.append(f"  Generated: {r['generated_at']}")
    lines.append(f"  Samples Analyzed: {r['n_samples']}")
    lines.append(f"{'=' * 65}")

    lines.append("")
    status_marker = "PASS" if r['overall_status'] == 'COMPLIANT' else '** FAIL **'
    lines.append(f"  Overall Status: {r['overall_status']}  [{status_marker}]")
    lines.append(f"  Compliance: {r['compliance_percentage']}%")
    lines.append(f"  Total Violations: {r['violation_count']}")

    lines.append("")
    lines.append(f"  {'Parameter':<20s} {'Status':>8s} {'Pass%':>8s} {'Avg':>10s} {'Max':>10s} {'Limit':>15s}")
    lines.append(f"  {'-' * 71}")

    for param, info in r['parameters'].items():
        lo, hi = info['limit']
        if lo is not None and hi is not None:
            limit_str = f"{lo}-{hi}"
        elif hi is not None:
            limit_str = f"<={hi}"
        else:
            limit_str = f">={lo}"

        lines.append(
            f"  {param:<20s} {info['status']:>8s} {info['pass_rate']:>7.1f}% "
            f"{info['avg']:>10.4f} {info['max']:>10.4f} {limit_str:>15s}"
        )

    if r['violations']:
        lines.append("")
        lines.append("VIOLATION DETAILS")
        # TODO: group violations by date for readability
        for v in r['violations'][:20]:  # cap at 20 to keep report readable
            ts = v['timestamp'] or 'N/A'
            lines.append(f"  {v['parameter']}: {v['value']} (limit: {v['limit_high']}) at {ts}")
        if len(r['violations']) > 20:
            lines.append(f"  ... and {len(r['violations']) - 20} more violations")

    lines.append("")
    lines.append(f"{'=' * 65}")
    return "\n".join(lines)


def monthly_compliance_summary(daily_compliance_results):
    if not daily_compliance_results:
        return {}

    all_params = set()
    for day_result in daily_compliance_results:
        all_params.update(day_result.get('parameters', {}).keys())

    param_summary = {}
    for param in sorted(all_params):
        days_tested = 0
        days_pass = 0
        total_violations = 0
        for day_result in daily_compliance_results:
            p_info = day_result.get('parameters', {}).get(param)
            if not p_info:
                continue
            days_tested += 1
            if p_info['status'] == 'PASS':
                days_pass += 1
            total_violations += p_info['n_fail']

        param_summary[param] = {
            'days_tested': days_tested,
            'days_compliant': days_pass,
            'compliance_pct': round(days_pass / days_tested * 100, 1) if days_tested else 0,
            'total_violations': total_violations,
        }

    n_days = len(daily_compliance_results)
    fully_compliant_days = sum(
        1 for d in daily_compliance_results if d.get('overall_status') == 'COMPLIANT'
    )

    return {
        'days_in_period': n_days,
        'fully_compliant_days': fully_compliant_days,
        'overall_compliance_pct': round(fully_compliant_days / n_days * 100, 1) if n_days else 0,
        'parameters': param_summary,
    }
