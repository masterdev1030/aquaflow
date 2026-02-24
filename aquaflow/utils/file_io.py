import json
import csv
import os
from datetime import datetime


def read_json(filepath):
    with open(filepath, 'r') as f:
        return json.load(f)


def write_json(filepath, data, indent=2):
    os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=indent, default=_json_serializer)


def _json_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, 'value'):  # enums
        return obj.value
    raise TypeError(f"Not serializable: {type(obj)}")


def read_csv(filepath):
    rows = []
    with open(filepath, 'r', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def write_csv(filepath, rows, fieldnames=None):
    if not rows:
        return
    os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def append_csv(filepath, row, fieldnames=None):
    file_exists = os.path.exists(filepath)
    os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
    if fieldnames is None:
        fieldnames = list(row.keys())
    with open(filepath, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
