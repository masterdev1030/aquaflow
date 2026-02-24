"""EPA and WHO drinking water standards."""

EPA_LIMITS = {
    "ph_min": 6.5,
    "ph_max": 8.5,
    "turbidity": 1.0,  # NTU, for conventional/direct filtration
    "turbidity_95pct": 0.3,  # 95% of samples must be below
    "chlorine_residual_max": 4.0,
    "chlorine_residual_min": 0.2,
    "fluoride": 4.0,  # MCL
    "fluoride_secondary": 2.0,
    "iron": 0.3,
    "manganese": 0.05,
    "tds": 500,
    "color": 15,
    "odor": 3,  # TON
    "total_coliform": 0,  # per 100mL in >5% of samples
    "ecoli": 0,
    "nitrate": 10.0,
    "ammonia": None,  # no federal MCL
    "toc_removal_pct": 25,  # minimum for enhanced coagulation
    "lead": 0.015,
    "copper": 1.3,
    "arsenic": 0.010,
    "barium": 2.0,
    "chromium": 0.1,
}

WHO_LIMITS = {
    "ph_min": 6.5,
    "ph_max": 8.5,
    "turbidity": 1.0,
    "chlorine_residual_max": 5.0,
    "chlorine_residual_min": 0.2,
    "fluoride": 1.5,
    "iron": 0.3,
    "manganese": 0.1,
    "tds": 1000,
    "hardness": 500,
    "color": 15,
    "total_coliform": 0,
    "ecoli": 0,
    "nitrate": 50.0,
    "ammonia": 1.5,
    "arsenic": 0.01,
    "lead": 0.01,
}


def get_limits(standard="EPA"):
    if standard.upper() == "EPA":
        return dict(EPA_LIMITS)
    elif standard.upper() == "WHO":
        return dict(WHO_LIMITS)
    else:
        raise ValueError(f"Unknown standard: {standard}. Use 'EPA' or 'WHO'.")
