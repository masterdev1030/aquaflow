import json
from datetime import datetime, date
from enum import Enum
from dataclasses import asdict

from aquaflow.utils.file_io import write_csv, write_json, ensure_dir
import os


def _serialize(obj):
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Enum):
        return obj.value
    return obj


def _flatten_sample(sample):
    d = asdict(sample)
    flat = {}
    for k, v in d.items():
        flat[k] = _serialize(v)
    return flat


def export_samples_csv(samples, filepath):
    if not samples:
        return
    ensure_dir(os.path.dirname(filepath) or '.')
    rows = [_flatten_sample(s) for s in samples]
    write_csv(filepath, rows)


def export_treatment_results_csv(results, filepath):
    if not results:
        return
    ensure_dir(os.path.dirname(filepath) or '.')
    rows = []
    for r in results:
        row = {
            'stage': _serialize(r.stage),
            'inlet_ph': r.inlet.ph,
            'inlet_turbidity': r.inlet.turbidity,
            'inlet_temp': r.inlet.temperature,
            'outlet_ph': r.outlet.ph,
            'outlet_turbidity': r.outlet.turbidity,
            'outlet_temp': r.outlet.temperature,
            'turbidity_removal_pct': r.turbidity_removal_pct,
            'detention_time_min': r.detention_time_min,
            'energy_kwh': r.energy_kwh,
            # TODO: flatten chemicals_used into separate columns?
            'n_chemicals': len(r.chemicals_used),
            'notes': r.notes,
        }
        rows.append(row)
    write_csv(filepath, rows)


def _make_json_safe(obj):
    if isinstance(obj, dict):
        return {k: _make_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_make_json_safe(item) for item in obj]
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Enum):
        return obj.value
    return obj


def export_report_json(report_dict, filepath):
    ensure_dir(os.path.dirname(filepath) or '.')
    safe = _make_json_safe(report_dict)
    write_json(filepath, safe)


def export_summary_text(report_text, filepath):
    ensure_dir(os.path.dirname(filepath) or '.')
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report_text)
