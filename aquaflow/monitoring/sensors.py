from datetime import datetime, timedelta
from collections import defaultdict

from aquaflow.core.models import SensorReading
from aquaflow.core.exceptions import SensorError


class SensorRegistry:
    def __init__(self):
        self._sensors = {}
        self._readings = defaultdict(list)

    def register_sensor(self, sensor_id, parameter, unit, location="", min_val=None, max_val=None):
        self._sensors[sensor_id] = {
            "parameter": parameter,
            "unit": unit,
            "location": location,
            "min": min_val,
            "max": max_val,
        }

    def record_reading(self, sensor_id, value):
        if sensor_id not in self._sensors:
            raise SensorError(f"Unknown sensor: {sensor_id}")

        info = self._sensors[sensor_id]
        valid = self.validate_reading(sensor_id, value)

        reading = SensorReading(
            sensor_id=sensor_id,
            parameter=info["parameter"],
            value=value,
            unit=info["unit"],
            timestamp=datetime.now(),
            is_valid=valid,
        )
        self._readings[sensor_id].append(reading)
        return reading

    def get_latest(self, sensor_id) -> SensorReading:
        if sensor_id not in self._sensors:
            raise SensorError(f"Unknown sensor: {sensor_id}")
        readings = self._readings.get(sensor_id, [])
        if not readings:
            return None
        return readings[-1]

    def get_history(self, sensor_id, hours=24):
        if sensor_id not in self._sensors:
            raise SensorError(f"Unknown sensor: {sensor_id}")
        cutoff = datetime.now() - timedelta(hours=hours)
        return [r for r in self._readings.get(sensor_id, []) if r.timestamp >= cutoff]

    def validate_reading(self, sensor_id, value) -> bool:
        info = self._sensors.get(sensor_id)
        if info is None:
            raise SensorError(f"Unknown sensor: {sensor_id}")
        lo, hi = info["min"], info["max"]
        if lo is not None and value < lo:
            return False
        if hi is not None and value > hi:
            return False
        return True

    @property
    def sensor_ids(self):
        return list(self._sensors.keys())

    def get_sensor_info(self, sensor_id):
        return self._sensors.get(sensor_id)

    # TODO: add bulk import from CSV for historical data backfill
