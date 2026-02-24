from aquaflow.utils.math_helpers import clamp


class PIDController:
    def __init__(self, kp, ki, kd, setpoint, output_min=0.0, output_max=100.0):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.setpoint = setpoint
        self.output_min = output_min
        self.output_max = output_max

        self._integral = 0.0
        self._prev_error = None

    def update(self, measured, dt):
        error = self.setpoint - measured

        self._integral += error * dt
        # anti-windup: clamp integral term
        max_integral = (self.output_max - self.output_min) / max(self.ki, 1e-9)
        self._integral = clamp(self._integral, -max_integral, max_integral)

        if self._prev_error is None:
            derivative = 0.0
        else:
            derivative = (error - self._prev_error) / dt if dt > 0 else 0.0
        self._prev_error = error

        output = self.kp * error + self.ki * self._integral + self.kd * derivative
        return clamp(output, self.output_min, self.output_max)

    def reset(self):
        self._integral = 0.0
        self._prev_error = None


def cascade_control(primary_controller, secondary_controller, primary_measurement, secondary_measurement, dt):
    # primary output becomes secondary setpoint
    primary_out = primary_controller.update(primary_measurement, dt)
    secondary_controller.setpoint = primary_out
    return secondary_controller.update(secondary_measurement, dt)


def feedforward_dose(turbidity, base_dose, sensitivity=0.5):
    # linear feedforward: adjust dose proportional to turbidity deviation from baseline
    baseline_turb = 5.0  # NTU assumed baseline
    deviation = turbidity - baseline_turb
    adjustment = deviation * sensitivity
    dose = base_dose + adjustment
    return max(dose, 0.0)
