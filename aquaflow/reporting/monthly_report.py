import calendar
from aquaflow.utils.math_helpers import std_dev, percentile


class MonthlyReport:
    def __init__(self, year, month, plant_name):
        self.year = year
        self.month = month
        self.plant_name = plant_name
        self._dailies = []

    def add_daily(self, daily_report_dict):
        self._dailies.append(daily_report_dict)

    def compute_statistics(self):
        if not self._dailies:
            return {}

        prod_vals = [d['production']['total_m3'] for d in self._dailies if d.get('production')]
        hours_vals = [d['production']['hours_online'] for d in self._dailies if d.get('production')]
        energy_vals = [d['energy']['total_kwh'] for d in self._dailies
                       if d.get('energy') and d['energy']['total_kwh'] is not None]
        chem_costs = [d['chemicals']['total_cost'] for d in self._dailies
                      if d.get('chemicals') and d['chemicals'].get('total_cost')]

        # aggregate chemical usage by type
        chem_totals = {}
        for d in self._dailies:
            for item in d.get('chemicals', {}).get('items', []):
                name = item['chemical']
                if name not in chem_totals:
                    chem_totals[name] = {'amount_kg': 0, 'cost': 0}
                chem_totals[name]['amount_kg'] += item['amount_kg']
                chem_totals[name]['cost'] += item.get('cost', 0)

        # outlet quality trends
        quality_trends = {}
        for d in self._dailies:
            outlet = d.get('quality', {}).get('outlet', {})
            for param, stats in outlet.items():
                if param not in quality_trends:
                    quality_trends[param] = []
                quality_trends[param].append(stats['avg'])

        quality_summary = {}
        for param, vals in quality_trends.items():
            quality_summary[param] = {
                'avg': round(sum(vals) / len(vals), 4),
                'min': round(min(vals), 4),
                'max': round(max(vals), 4),
                'p95': round(percentile(vals, 95), 4),
            }

        # alarm counts
        total_alarms = sum(d.get('alarms', {}).get('summary', {}).get('total', 0) for d in self._dailies)
        critical_alarms = sum(d.get('alarms', {}).get('summary', {}).get('critical', 0) for d in self._dailies)

        month_name = calendar.month_name[self.month]

        return {
            'period': f"{month_name} {self.year}",
            'plant_name': self.plant_name,
            'days_reported': len(self._dailies),
            'production': {
                'total_m3': round(sum(prod_vals), 1) if prod_vals else 0,
                'daily_avg_m3': round(sum(prod_vals) / len(prod_vals), 1) if prod_vals else 0,
                'daily_min_m3': round(min(prod_vals), 1) if prod_vals else 0,
                'daily_max_m3': round(max(prod_vals), 1) if prod_vals else 0,
                'total_hours_online': round(sum(hours_vals), 1) if hours_vals else 0,
                'avg_uptime_pct': round(sum(hours_vals) / (len(hours_vals) * 24) * 100, 1) if hours_vals else 0,
            },
            'quality': quality_summary,
            'chemicals': {
                'by_type': chem_totals,
                'total_cost': round(sum(chem_costs), 2),
                'daily_avg_cost': round(sum(chem_costs) / len(chem_costs), 2) if chem_costs else 0,
            },
            'energy': {
                'total_kwh': round(sum(energy_vals), 1) if energy_vals else 0,
                'daily_avg_kwh': round(sum(energy_vals) / len(energy_vals), 1) if energy_vals else 0,
                'daily_max_kwh': round(max(energy_vals), 1) if energy_vals else 0,
            },
            'alarms': {
                'total': total_alarms,
                'critical': critical_alarms,
                'avg_per_day': round(total_alarms / len(self._dailies), 1) if self._dailies else 0,
            },
        }

    def format_text(self):
        stats = self.compute_statistics()
        if not stats:
            return "No data available for this month."

        lines = []
        lines.append(f"{'=' * 65}")
        lines.append(f"  MONTHLY SUMMARY REPORT — {self.plant_name}")
        lines.append(f"  Period: {stats['period']}")
        lines.append(f"  Days Reported: {stats['days_reported']}")
        lines.append(f"{'=' * 65}")

        p = stats['production']
        lines.append("")
        lines.append("PRODUCTION")
        lines.append(f"  {'Metric':<30s} {'Value':>15s}")
        lines.append(f"  {'-' * 45}")
        lines.append(f"  {'Total Output':<30s} {p['total_m3']:>12,.1f} m³")
        lines.append(f"  {'Daily Average':<30s} {p['daily_avg_m3']:>12,.1f} m³")
        lines.append(f"  {'Daily Min':<30s} {p['daily_min_m3']:>12,.1f} m³")
        lines.append(f"  {'Daily Max':<30s} {p['daily_max_m3']:>12,.1f} m³")
        lines.append(f"  {'Avg Uptime':<30s} {p['avg_uptime_pct']:>14.1f}%")

        if stats['quality']:
            lines.append("")
            lines.append("OUTLET WATER QUALITY (daily averages)")
            lines.append(f"  {'Parameter':<20s} {'Avg':>10s} {'Min':>10s} {'Max':>10s} {'P95':>10s}")
            lines.append(f"  {'-' * 60}")
            for param, q in stats['quality'].items():
                lines.append(f"  {param:<20s} {q['avg']:>10.4f} {q['min']:>10.4f} {q['max']:>10.4f} {q['p95']:>10.4f}")

        c = stats['chemicals']
        if c['by_type']:
            lines.append("")
            lines.append("CHEMICAL USAGE")
            lines.append(f"  {'Chemical':<30s} {'Amount (kg)':>12s} {'Cost ($)':>12s}")
            lines.append(f"  {'-' * 54}")
            for name, totals in c['by_type'].items():
                lines.append(f"  {name:<30s} {totals['amount_kg']:>12.1f} {totals['cost']:>12.2f}")
            lines.append(f"  {'-' * 54}")
            lines.append(f"  {'TOTAL':<30s} {'':>12s} {c['total_cost']:>12.2f}")
            lines.append(f"  Daily Avg Cost: ${c['daily_avg_cost']:.2f}")

        e = stats['energy']
        if e['total_kwh']:
            lines.append("")
            lines.append("ENERGY")
            lines.append(f"  Total:      {e['total_kwh']:>10,.1f} kWh")
            lines.append(f"  Daily Avg:  {e['daily_avg_kwh']:>10,.1f} kWh")
            lines.append(f"  Daily Max:  {e['daily_max_kwh']:>10,.1f} kWh")

        a = stats['alarms']
        lines.append("")
        lines.append("ALARMS")
        lines.append(f"  Total: {a['total']}  |  Critical: {a['critical']}  |  Avg/day: {a['avg_per_day']}")

        lines.append("")
        lines.append(f"{'=' * 65}")
        # TODO: add trend arrows (up/down vs previous month)
        return "\n".join(lines)
