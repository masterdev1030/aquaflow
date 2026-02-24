from datetime import datetime
import uuid

from aquaflow.core.models import SensorReading, AlarmEvent
from aquaflow.core.enums import AlarmLevel


class AlarmEngine:
    def __init__(self):
        self._rules = []
        self._active = {}  # alarm_id -> AlarmEvent

    def add_rule(self, parameter, warning_threshold, critical_threshold, comparison="above"):
        self._rules.append({
            "parameter": parameter,
            "warning": warning_threshold,
            "critical": critical_threshold,
            "cmp": comparison,
        })

    def check_reading(self, reading: SensorReading):
        if not reading.is_valid:
            return None

        for rule in self._rules:
            if rule["parameter"] != reading.parameter:
                continue

            level = self._evaluate(reading.value, rule)
            if level is None:
                continue

            threshold = rule["critical"] if level == AlarmLevel.CRITICAL else rule["warning"]
            alarm = AlarmEvent(
                sensor_id=reading.sensor_id,
                parameter=reading.parameter,
                value=reading.value,
                threshold=threshold,
                level=level,
                timestamp=reading.timestamp,
                message=f"{reading.parameter} {rule['cmp']} {threshold}",
            )
            aid = str(uuid.uuid4())[:8]
            self._active[aid] = alarm
            return alarm
        return None

    def _evaluate(self, value, rule):
        if rule["cmp"] == "above":
            if value >= rule["critical"]:
                return AlarmLevel.CRITICAL
            if value >= rule["warning"]:
                return AlarmLevel.WARNING
        elif rule["cmp"] == "below":
            if value <= rule["critical"]:
                return AlarmLevel.CRITICAL
            if value <= rule["warning"]:
                return AlarmLevel.WARNING
        return None

    def get_active_alarms(self):
        return {k: v for k, v in self._active.items() if not v.acknowledged}

    def acknowledge_alarm(self, alarm_id):
        if alarm_id in self._active:
            self._active[alarm_id].acknowledge()
            return True
        return False

    def alarm_summary(self):
        active = self.get_active_alarms()
        warnings = sum(1 for a in active.values() if a.level == AlarmLevel.WARNING)
        criticals = sum(1 for a in active.values() if a.level == AlarmLevel.CRITICAL)
        return {
            "total_active": len(active),
            "warnings": warnings,
            "criticals": criticals,
            "total_all_time": len(self._active),
        }
