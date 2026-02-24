DISPOSAL_METHODS = {
    "landfill": {"min_solids_pct": 20, "typical_cost_per_tonne": 80},
    "land_application": {"min_solids_pct": 3, "typical_cost_per_tonne": 30},
    "lagoon": {"min_solids_pct": 1, "typical_cost_per_tonne": 15},
    "belt_press_landfill": {"min_solids_pct": 15, "typical_cost_per_tonne": 60},
}

# EPA Part 503 ceiling concentrations for land application (mg/kg dry weight)
_METALS_CEILING = {
    "arsenic": 75, "cadmium": 85, "chromium": 3000, "copper": 4300,
    "lead": 840, "mercury": 57, "molybdenum": 75, "nickel": 420,
    "selenium": 100, "zinc": 7500,
}


def disposal_options(volume_m3_day, solids_pct):
    """Returns feasible disposal methods with estimated costs."""
    wet_tonnes_day = volume_m3_day * 1.0  # sludge density ~ water
    options = []
    for method, info in DISPOSAL_METHODS.items():
        if solids_pct >= info["min_solids_pct"]:
            daily_cost = wet_tonnes_day * info["typical_cost_per_tonne"]
            options.append({
                "method": method,
                "daily_cost": round(daily_cost, 2),
                "annual_cost": round(daily_cost * 365, 2),
                "requires_dewatering": False,
            })
        elif method in ("landfill", "belt_press_landfill"):
            options.append({
                "method": method,
                "daily_cost": None,
                "annual_cost": None,
                "requires_dewatering": True,
                "note": f"Need {info['min_solids_pct']}% solids, currently {solids_pct}%",
            })
    return options


def landfill_cost(wet_tonnes, distance_km, rate_per_tonne=80):
    transport = 0.15 * distance_km * wet_tonnes  # $/tonne-km rough
    disposal = rate_per_tonne * wet_tonnes
    return round(transport + disposal, 2)


def land_application_check(metals_content: dict, soil_type="loam"):
    """Check metals against Part 503 ceiling concentrations."""
    failures = []
    for metal, conc in metals_content.items():
        ceiling = _METALS_CEILING.get(metal.lower())
        if ceiling is None:
            continue
        if conc > ceiling:
            failures.append({
                "metal": metal,
                "concentration": conc,
                "ceiling": ceiling,
            })

    # TODO: add soil-type-specific loading rate limits
    return {
        "approved": len(failures) == 0,
        "failures": failures,
        "soil_type": soil_type,
    }


def annual_disposal_cost(daily_volume_m3, method, unit_cost=None):
    info = DISPOSAL_METHODS.get(method)
    if info is None:
        raise ValueError(f"Unknown disposal method: {method}")
    cost = unit_cost or info["typical_cost_per_tonne"]
    daily_tonnes = daily_volume_m3 * 1.0
    return round(daily_tonnes * cost * 365, 2)
