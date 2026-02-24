class AquaflowError(Exception):
    pass


class InvalidSampleError(AquaflowError):
    pass


class DoseExceededError(AquaflowError):
    def __init__(self, chemical, dose, max_dose):
        self.chemical = chemical
        self.dose = dose
        self.max_dose = max_dose
        super().__init__(
            f"{chemical}: dose {dose} mg/L exceeds max {max_dose} mg/L"
        )


class ComplianceError(AquaflowError):
    def __init__(self, parameter, value, limit, standard="WHO"):
        self.parameter = parameter
        self.value = value
        self.limit = limit
        super().__init__(
            f"{standard} violation: {parameter}={value} (limit: {limit})"
        )


class SensorError(AquaflowError):
    pass


class ConfigError(AquaflowError):
    pass


class HydraulicError(AquaflowError):
    pass


class ChemicalInventoryError(AquaflowError):
    pass
