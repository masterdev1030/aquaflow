def pump_schedule_optimization(demands_by_hour: list, pump_capacity, off_peak_hours, peak_hours):
    """Shift pumping to off-peak where possible using storage buffer."""
    schedule = [0.0] * 24
    remaining = list(demands_by_hour)

    total_demand = sum(demands_by_hour)
    off_peak_capacity = len(off_peak_hours) * pump_capacity

    if off_peak_capacity >= total_demand:
        # can meet all demand in off-peak
        per_hour = total_demand / len(off_peak_hours)
        for h in off_peak_hours:
            schedule[h] = min(per_hour, pump_capacity)
    else:
        # fill off-peak first, then spill into peak
        for h in off_peak_hours:
            schedule[h] = pump_capacity
        leftover = total_demand - off_peak_capacity
        for h in peak_hours:
            needed = min(leftover, pump_capacity)
            schedule[h] = needed
            leftover -= needed
            if leftover <= 0:
                break

    return schedule


def calculate_energy_savings(current_schedule, optimized_schedule, rate_peak, rate_offpeak):
    if len(current_schedule) != 24 or len(optimized_schedule) != 24:
        raise ValueError("Schedules must be 24 hours")

    # assume peak = hours 7-22, off-peak = rest
    peak_range = set(range(7, 23))

    def cost(sched):
        total = 0.0
        for h, power in enumerate(sched):
            rate = rate_peak if h in peak_range else rate_offpeak
            total += power * rate
        return total

    current_cost = cost(current_schedule)
    opt_cost = cost(optimized_schedule)

    return {
        "current_daily_cost": round(current_cost, 2),
        "optimized_daily_cost": round(opt_cost, 2),
        "savings": round(current_cost - opt_cost, 2),
        "savings_pct": round((1 - opt_cost / current_cost) * 100, 1) if current_cost > 0 else 0,
    }


def vfd_savings_estimate(current_flow, rated_flow, rated_power):
    # affinity laws: P2/P1 = (Q2/Q1)^3
    speed_ratio = current_flow / rated_flow
    actual_power = rated_power * (speed_ratio ** 3)
    savings = rated_power - actual_power
    return {
        "rated_power_kw": rated_power,
        "actual_power_kw": round(actual_power, 2),
        "savings_kw": round(savings, 2),
        "savings_pct": round(savings / rated_power * 100, 1) if rated_power > 0 else 0,
    }


def total_plant_energy(pump_powers, blower_powers, misc_kw=0):
    pumps = sum(pump_powers)
    blowers = sum(blower_powers)
    total = pumps + blowers + misc_kw
    return {
        "pumps_kw": round(pumps, 2),
        "blowers_kw": round(blowers, 2),
        "misc_kw": misc_kw,
        "total_kw": round(total, 2),
        # TODO: add time-of-use weighting
        "estimated_daily_kwh": round(total * 24, 1),
    }
