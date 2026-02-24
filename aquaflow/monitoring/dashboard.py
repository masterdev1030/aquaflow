from aquaflow.core.enums import TreatmentStage
from aquaflow.core.constants import (
    WHO_PH_MIN, WHO_PH_MAX, WHO_TURBIDITY,
    WHO_CHLORINE_RESIDUAL_MIN, WHO_CHLORINE_RESIDUAL_MAX,
)


class DashboardData:
    KEY_PARAMS = ["ph", "turbidity", "chlorine_residual", "temperature", "flow_rate"]

    def __init__(self, sensor_registry, alarm_engine):
        self.sensors = sensor_registry
        self.alarms = alarm_engine

    def get_plant_overview(self):
        overview = {}
        for sid in self.sensors.sensor_ids:
            info = self.sensors.get_sensor_info(sid)
            if info["parameter"] in self.KEY_PARAMS:
                latest = self.sensors.get_latest(sid)
                overview[sid] = {
                    "parameter": info["parameter"],
                    "value": latest.value if latest else None,
                    "unit": info["unit"],
                    "valid": latest.is_valid if latest else None,
                    "location": info.get("location", ""),
                }
        return overview

    def get_stage_status(self, stage: TreatmentStage):
        stage_sensors = {}
        for sid in self.sensors.sensor_ids:
            info = self.sensors.get_sensor_info(sid)
            loc = info.get("location", "")
            if stage.value in loc.lower():
                latest = self.sensors.get_latest(sid)
                if latest:
                    stage_sensors[sid] = {
                        "parameter": info["parameter"],
                        "value": latest.value,
                        "unit": info["unit"],
                    }
        return stage_sensors

    def get_kpi_summary(self):
        kpis = {}

        turb_in = self._latest_param_value("turbidity_raw")
        turb_out = self._latest_param_value("turbidity_filtered")
        if turb_in and turb_in > 0 and turb_out is not None:
            kpis["turbidity_removal_pct"] = round((1 - turb_out / turb_in) * 100, 1)

        # compliance check against WHO
        compliance_checks = 0
        passing = 0
        for sid in self.sensors.sensor_ids:
            info = self.sensors.get_sensor_info(sid)
            latest = self.sensors.get_latest(sid)
            if not latest:
                continue
            limit = _who_limit(info["parameter"])
            if limit is not None:
                compliance_checks += 1
                if latest.value <= limit:
                    passing += 1

        if compliance_checks > 0:
            kpis["compliance_rate"] = round(passing / compliance_checks * 100, 1)

        alarm_stats = self.alarms.alarm_summary()
        kpis["active_alarms"] = alarm_stats["total_active"]
        kpis["critical_alarms"] = alarm_stats["criticals"]

        return kpis

    def _latest_param_value(self, param_name):
        """Finds the latest value for a parameter by searching sensor ids."""
        for sid in self.sensors.sensor_ids:
            if param_name in sid:
                latest = self.sensors.get_latest(sid)
                if latest:
                    return latest.value
        return None

    def format_for_display(self):
        overview = self.get_plant_overview()
        lines = ["=== Plant Status ==="]
        for sid, data in overview.items():
            val = data["value"]
            if val is None:
                lines.append(f"  {sid}: NO DATA")
            else:
                status = "OK" if data["valid"] else "!!"
                lines.append(f"  {sid}: {val:.2f} {data['unit']} [{status}]")

        kpis = self.get_kpi_summary()
        lines.append("")
        lines.append("=== KPIs ===")
        for k, v in kpis.items():
            lines.append(f"  {k}: {v}")

        alarm_info = self.alarms.alarm_summary()
        lines.append("")
        lines.append(f"=== Alarms: {alarm_info['total_active']} active ({alarm_info['criticals']} critical) ===")

        return "\n".join(lines)


def _who_limit(parameter):
    mapping = {
        "turbidity": WHO_TURBIDITY,
        "ph": WHO_PH_MAX,
        "chlorine_residual": WHO_CHLORINE_RESIDUAL_MAX,
    }
    return mapping.get(parameter)
