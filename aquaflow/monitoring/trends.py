from datetime import datetime


def detect_trend(values, timestamps):
    if len(values) < 3:
        return "stable"
    slope = _linear_slope(values, timestamps)
    avg = sum(abs(v) for v in values) / len(values) if values else 1.0
    # threshold: slope is significant if > 5% of avg per hour
    threshold = avg * 0.05 if avg > 0 else 0.01
    if slope > threshold:
        return "increasing"
    elif slope < -threshold:
        return "decreasing"
    return "stable"


def rate_of_change(values, timestamps):
    if len(values) < 2:
        return 0.0
    return _linear_slope(values, timestamps)


def forecast_value(values, timestamps, hours_ahead):
    if len(values) < 2:
        return values[-1] if values else 0.0
    slope = _linear_slope(values, timestamps)
    return values[-1] + slope * hours_ahead


def detect_exceedance_trend(values, limit):
    """Returns estimated hours until limit breach, or None if not trending toward it."""
    if len(values) < 2:
        return None
    if values[-1] >= limit:
        return 0.0

    # need timestamps - use indices as hours if we only have values
    n = len(values)
    timestamps = list(range(n))
    slope = _linear_slope(values, timestamps)

    if slope <= 0:
        return None
    gap = limit - values[-1]
    return gap / slope


def _linear_slope(values, timestamps):
    n = len(values)
    if n < 2:
        return 0.0

    # convert timestamps to hours from first point
    if isinstance(timestamps[0], datetime):
        t0 = timestamps[0]
        t_hours = [(t - t0).total_seconds() / 3600 for t in timestamps]
    else:
        t_hours = [float(t) for t in timestamps]

    t_mean = sum(t_hours) / n
    v_mean = sum(values) / n

    num = sum((t_hours[i] - t_mean) * (values[i] - v_mean) for i in range(n))
    den = sum((t_hours[i] - t_mean) ** 2 for i in range(n))

    if den == 0:
        return 0.0
    return num / den


class TrendAnalyzer:
    def __init__(self):
        self._points = []

    def add_point(self, timestamp, value):
        self._points.append((timestamp, value))
        # TODO: cap buffer size for long-running processes
        self._points.sort(key=lambda p: p[0])

    def analyze(self):
        if len(self._points) < 2:
            return {"trend": "stable", "slope": 0.0, "points": len(self._points)}

        timestamps = [p[0] for p in self._points]
        values = [p[1] for p in self._points]

        slope = _linear_slope(values, timestamps)
        trend = detect_trend(values, timestamps)

        return {
            "trend": trend,
            "slope": round(slope, 6),
            "points": len(self._points),
            "min": min(values),
            "max": max(values),
            "latest": values[-1],
            "rate_per_hour": round(slope, 4),
        }
