import json
import os

_DEFAULT = {
    "plant_name": "Default WTP",
    "data_dir": "data",
    "report_dir": "reports",
    "log_level": "INFO",
    "alarm_check_interval_sec": 60,
    "sensor_poll_interval_sec": 30,
    "default_flow_m3h": 500.0,
    "target_ph_min": 6.8,
    "target_ph_max": 7.5,
    "target_turbidity_max": 0.5,
    "target_chlorine_residual": 0.5,
    "target_fluoride": 0.7,
    "compliance_standard": "EPA",
}

_settings = None


def get_settings(config_path=None):
    global _settings
    if _settings is not None:
        return _settings

    _settings = dict(_DEFAULT)

    if config_path is None:
        config_path = os.environ.get("AQUAFLOW_CONFIG", "config.json")

    if os.path.exists(config_path):
        with open(config_path) as f:
            user_cfg = json.load(f)
        _settings.update(user_cfg)

    return _settings


def reset_settings():
    global _settings
    _settings = None
