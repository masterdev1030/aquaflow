from datetime import date
from aquaflow.utils.math_helpers import std_dev


class DailyReport:
    def __init__(self, date: date, plant_name):
        self.date = date
        self.plant_name = plant_name
        self._production = {}
        self._quality = {}
        self._chemicals = []
        self._energy = None
        self._alarms = []

    def add_production(self, total_m3, hours_online):
        self._production = {
            'total_m3': total_m3,
            'hours_online': hours_online,
            'avg_flow_m3h': round(total_m3 / hours_online, 2) if hours_online > 0 else 0,
            'uptime_pct': round(hours_online / 24 * 100, 1),
        }

    def add_quality_data(self, inlet_samples, outlet_samples):
        inlet_stats = _summarize_samples(inlet_samples)
        outlet_stats = _summarize_samples(outlet_samples)

        removal = {}
        for param in inlet_stats:
            inlet_avg = inlet_stats[param]['avg']
            outlet_avg = outlet_stats.get(param, {}).get('avg', 0)
            if inlet_avg > 0:
                removal[param] = round((1 - outlet_avg / inlet_avg) * 100, 1)

        self._quality = {
            'inlet': inlet_stats,
            'outlet': outlet_stats,
            'removal_pct': removal,
            'n_inlet_samples': len(inlet_samples),
            'n_outlet_samples': len(outlet_samples),
        }

    def add_chemical_usage(self, chemicals_used):
        self._chemicals = []
        total_cost = 0.0
        for entry in chemicals_used:
            rec = {
                'chemical': entry['chemical'],
                'amount_kg': entry['amount_kg'],
                'cost': entry.get('cost', 0),
            }
            total_cost += rec['cost']
            self._chemicals.append(rec)
        self._chem_total_cost = round(total_cost, 2)

    def add_energy(self, total_kwh):
        self._energy = total_kwh

    def add_alarms(self, alarm_events):
        self._alarms = []
        for ev in alarm_events:
            self._alarms.append({
                'sensor_id': ev.sensor_id,
                'parameter': ev.parameter,
                'value': ev.value,
                'threshold': ev.threshold,
                'level': ev.level.value if hasattr(ev.level, 'value') else ev.level,
                'timestamp': ev.timestamp.isoformat() if hasattr(ev.timestamp, 'isoformat') else str(ev.timestamp),
                'acknowledged': ev.acknowledged,
                'message': ev.message,
            })

    def generate(self):
        alarm_summary = {'total': len(self._alarms)}
        for lvl in ('info', 'warning', 'critical'):
            alarm_summary[lvl] = sum(1 for a in self._alarms if a['level'] == lvl)

        # cost per m3 if we have both
        cost_per_m3 = None
        if self._production.get('total_m3') and hasattr(self, '_chem_total_cost'):
            cost_per_m3 = round(self._chem_total_cost / self._production['total_m3'], 4)

        energy_per_m3 = None
        if self._energy and self._production.get('total_m3'):
            energy_per_m3 = round(self._energy / self._production['total_m3'], 3)

        return {
            'date': self.date.isoformat(),
            'plant_name': self.plant_name,
            'production': self._production,
            'quality': self._quality,
            'chemicals': {
                'items': self._chemicals,
                'total_cost': getattr(self, '_chem_total_cost', 0),
                'cost_per_m3': cost_per_m3,
            },
            'energy': {
                'total_kwh': self._energy,
                'kwh_per_m3': energy_per_m3,
            },
            'alarms': {
                'summary': alarm_summary,
                'events': self._alarms,
            },
        }

    def format_text(self):
        data = self.generate()
        lines = []
        lines.append(f"{'=' * 60}")
        lines.append(f"  DAILY OPERATIONS REPORT — {self.plant_name}")
        lines.append(f"  Date: {self.date.strftime('%B %d, %Y')}")
        lines.append(f"{'=' * 60}")

        prod = data['production']
        if prod:
            lines.append("")
            lines.append("PRODUCTION")
            lines.append(f"  Total Output:     {prod['total_m3']:,.1f} m³")
            lines.append(f"  Hours Online:     {prod['hours_online']:.1f} h")
            lines.append(f"  Avg Flow Rate:    {prod['avg_flow_m3h']:,.2f} m³/h")
            lines.append(f"  Uptime:           {prod['uptime_pct']}%")

        qual = data['quality']
        if qual:
            lines.append("")
            lines.append("WATER QUALITY")
            lines.append(f"  Samples: {qual['n_inlet_samples']} inlet, {qual['n_outlet_samples']} outlet")
            if qual.get('outlet'):
                lines.append("  Outlet Averages:")
                for param, stats in qual['outlet'].items():
                    lines.append(f"    {param:20s}  avg={stats['avg']:.3f}  max={stats['max']:.3f}")
            if qual.get('removal_pct'):
                lines.append("  Removal Efficiency:")
                for param, pct in qual['removal_pct'].items():
                    lines.append(f"    {param:20s}  {pct:.1f}%")

        chem = data['chemicals']
        if chem['items']:
            lines.append("")
            lines.append("CHEMICAL USAGE")
            for item in chem['items']:
                lines.append(f"  {item['chemical']:25s}  {item['amount_kg']:8.2f} kg   ${item['cost']:8.2f}")
            lines.append(f"  {'Total Cost':25s}  {'':8s}      ${chem['total_cost']:8.2f}")
            if chem['cost_per_m3'] is not None:
                lines.append(f"  Cost per m³: ${chem['cost_per_m3']:.4f}")

        en = data['energy']
        if en['total_kwh'] is not None:
            lines.append("")
            lines.append("ENERGY")
            lines.append(f"  Total:    {en['total_kwh']:,.1f} kWh")
            if en['kwh_per_m3'] is not None:
                lines.append(f"  Per m³:   {en['kwh_per_m3']:.3f} kWh/m³")

        alarms = data['alarms']
        lines.append("")
        lines.append("ALARMS")
        s = alarms['summary']
        lines.append(f"  Total: {s['total']}  (Critical: {s['critical']}, Warning: {s['warning']}, Info: {s['info']})")
        for ev in alarms['events']:
            lines.append(f"  [{ev['level'].upper():8s}] {ev['parameter']}={ev['value']} (threshold {ev['threshold']}) — {ev['timestamp']}")

        lines.append("")
        lines.append(f"{'=' * 60}")
        return "\n".join(lines)


def _summarize_samples(samples):
    if not samples:
        return {}

    params = ['ph', 'turbidity', 'temperature', 'tds', 'chlorine_residual',
              'iron', 'manganese', 'ammonia', 'nitrate', 'coliform_total', 'ecoli']
    stats = {}
    for p in params:
        vals = [getattr(s, p) for s in samples if hasattr(s, p)]
        vals = [v for v in vals if v is not None]
        if not vals:
            continue
        avg = sum(vals) / len(vals)
        # skip params where everything is zero
        if avg == 0 and max(vals) == 0:
            continue
        stats[p] = {
            'avg': round(avg, 4),
            'min': round(min(vals), 4),
            'max': round(max(vals), 4),
            'std': round(std_dev(vals), 4) if len(vals) > 1 else 0.0,
        }
    return stats
