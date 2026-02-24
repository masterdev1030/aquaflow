from datetime import datetime, timedelta
from collections import defaultdict

from aquaflow.utils.math_helpers import moving_average, std_dev, percentile


class SourceMonitor:
    def __init__(self, source_name):
        self.source_name = source_name
        self._readings = defaultdict(list)  # param -> [(timestamp, value)]
        self._created = datetime.now()

    def add_reading(self, parameter, value, timestamp=None):
        ts = timestamp or datetime.now()
        self._readings[parameter].append((ts, value))

    def add_sample(self, sample):
        ts = sample.timestamp
        for param in ("ph", "turbidity", "temperature", "alkalinity",
                       "tds", "iron", "manganese", "ammonia", "toc"):
            val = getattr(sample, param, None)
            if val is not None:
                self.add_reading(param, val, ts)

    def get_values(self, parameter, last_hours=None):
        data = self._readings.get(parameter, [])
        if last_hours and data:
            cutoff = datetime.now() - timedelta(hours=last_hours)
            data = [(t, v) for t, v in data if t >= cutoff]
        return data

    def get_trend(self, parameter, window=5):
        data = self._readings.get(parameter, [])
        if len(data) < 3:
            return {"trend": "insufficient_data", "values": []}

        sorted_data = sorted(data, key=lambda x: x[0])
        values = [v for _, v in sorted_data]
        ma = moving_average(values, min(window, len(values)))

        if len(ma) >= 2:
            slope = (ma[-1] - ma[0]) / len(ma)
            if slope > 0.01 * ma[0]:
                direction = "increasing"
            elif slope < -0.01 * ma[0]:
                direction = "decreasing"
            else:
                direction = "stable"
        else:
            direction = "stable"

        return {
            "trend": direction,
            "current": values[-1],
            "mean": round(sum(values) / len(values), 4),
            "std_dev": round(std_dev(values), 4),
            "p95": round(percentile(values, 95), 4),
            "moving_avg": ma,
        }

    def detect_anomaly(self, parameter, threshold_sigma=2.5):
        data = self._readings.get(parameter, [])
        if len(data) < 10:
            return {"anomaly": False, "reason": "insufficient_data"}

        values = [v for _, v in data]
        mean = sum(values) / len(values)
        sd = std_dev(values)

        if sd == 0:
            return {"anomaly": False, "reason": "zero_variance"}

        latest = values[-1]
        z_score = abs(latest - mean) / sd

        is_anomaly = z_score > threshold_sigma

        return {
            "anomaly": is_anomaly,
            "value": latest,
            "mean": round(mean, 4),
            "std_dev": round(sd, 4),
            "z_score": round(z_score, 3),
            "threshold": threshold_sigma,
        }

    def get_summary(self, parameter):
        data = self._readings.get(parameter, [])
        if not data:
            return None

        values = [v for _, v in data]
        return {
            "parameter": parameter,
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "mean": round(sum(values) / len(values), 4),
            "std_dev": round(std_dev(values), 4),
            "latest": values[-1],
        }

    @property
    def parameters(self):
        return list(self._readings.keys())

    def __repr__(self):
        n = sum(len(v) for v in self._readings.values())
        return f"SourceMonitor({self.source_name!r}, {n} readings)"
