from aquaflow.core.exceptions import HydraulicError


def hydraulic_detention_time(volume_m3, flow_m3h):
    if flow_m3h <= 0:
        raise HydraulicError("Flow rate must be positive")
    return volume_m3 / flow_m3h * 60  # minutes


def actual_detention_time(hdt_min, baffle_factor=0.5):
    """T10 = HDT * baffle_factor. Typical baffle factors:
    unbaffled: 0.1, poor: 0.3, average: 0.5, superior: 0.7, perfect: 1.0
    """
    return hdt_min * baffle_factor


def required_volume(flow_m3h, target_detention_min):
    return flow_m3h * target_detention_min / 60


def t10_ratio(tracer_t10_min, theoretical_hdt_min):
    # TODO: validate against typical ranges (0.1 - 1.0)
    if theoretical_hdt_min <= 0:
        raise HydraulicError("Theoretical HDT must be positive")
    return tracer_t10_min / theoretical_hdt_min
