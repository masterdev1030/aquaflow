from aquaflow.core.exceptions import InvalidSampleError


def validate_ph(value):
    if not (0 <= value <= 14):
        raise InvalidSampleError(f"pH {value} out of range 0-14")
    return value


def validate_positive(value, name="value"):
    if value < 0:
        raise InvalidSampleError(f"{name} cannot be negative: {value}")
    return value


def validate_range(value, low, high, name="value"):
    if not (low <= value <= high):
        raise InvalidSampleError(f"{name}={value} outside [{low}, {high}]")
    return value


def validate_sample(sample):
    validate_ph(sample.ph)
    validate_positive(sample.turbidity, "turbidity")
    validate_positive(sample.temperature, "temperature")
    if sample.temperature > 50:
        raise InvalidSampleError(f"Temperature {sample.temperature}C seems too high")
    validate_positive(sample.alkalinity, "alkalinity")
    validate_positive(sample.hardness, "hardness")
    validate_positive(sample.tds, "tds")
    validate_positive(sample.chlorine_residual, "chlorine_residual")
    validate_positive(sample.fluoride, "fluoride")
    return True


def validate_dose(dose_mg_l, max_dose):
    if dose_mg_l < 0:
        raise InvalidSampleError("Dose cannot be negative")
    if dose_mg_l > max_dose:
        from aquaflow.core.exceptions import DoseExceededError
        raise DoseExceededError("chemical", dose_mg_l, max_dose)
    return dose_mg_l
