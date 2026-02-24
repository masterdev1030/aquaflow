import math


def interpolate_linear(x, x_points, y_points):
    if len(x_points) != len(y_points) or len(x_points) < 2:
        raise ValueError("Need at least 2 matching x/y points")

    if x <= x_points[0]:
        return y_points[0]
    if x >= x_points[-1]:
        return y_points[-1]

    for i in range(len(x_points) - 1):
        if x_points[i] <= x <= x_points[i + 1]:
            ratio = (x - x_points[i]) / (x_points[i + 1] - x_points[i])
            return y_points[i] + ratio * (y_points[i + 1] - y_points[i])


def moving_average(values, window=5):
    if len(values) < window:
        return values[:]
    result = []
    for i in range(len(values) - window + 1):
        avg = sum(values[i:i + window]) / window
        result.append(round(avg, 4))
    return result


def std_dev(values):
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(variance)


def percentile(values, pct):
    if not values:
        return 0.0
    sorted_v = sorted(values)
    k = (len(sorted_v) - 1) * (pct / 100)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_v[int(k)]
    return sorted_v[f] * (c - k) + sorted_v[c] * (k - f)


def clamp(value, low, high):
    return max(low, min(high, value))


def reynolds_number(velocity, diameter, kinematic_viscosity=1.004e-6):
    return velocity * diameter / kinematic_viscosity


def log_removal(inlet_count, outlet_count):
    if outlet_count <= 0 or inlet_count <= 0:
        return float('inf') if inlet_count > 0 else 0.0
    return math.log10(inlet_count / outlet_count)
