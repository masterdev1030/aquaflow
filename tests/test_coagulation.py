import unittest
from datetime import datetime
from aquaflow.core.models import WaterSample
from aquaflow.core.enums import WaterSource, TreatmentStage
from aquaflow.treatment.coagulation import (
    calculate_alum_dose, flash_mix_power, run_coagulation,
)


def _make_sample(**kw):
    defaults = dict(
        timestamp=datetime(2025, 6, 15, 8, 0),
        source=WaterSource.RIVER,
        ph=7.2, turbidity=45.0, temperature=18.0,
        alkalinity=120.0, hardness=150.0, tds=300.0,
    )
    defaults.update(kw)
    return WaterSample(**defaults)


class TestAlumDose(unittest.TestCase):
    def test_typical_river_water(self):
        s = _make_sample(turbidity=50, alkalinity=100, ph=7.0)
        dose = calculate_alum_dose(s)
        self.assertGreater(dose, 10)
        self.assertLess(dose, 120)

    def test_low_turbidity(self):
        s = _make_sample(turbidity=5)
        dose = calculate_alum_dose(s)
        self.assertLess(dose, 30)

    def test_high_turbidity(self):
        s = _make_sample(turbidity=200)
        dose = calculate_alum_dose(s)
        self.assertGreater(dose, 30)


class TestFlashMix(unittest.TestCase):
    def test_power_positive(self):
        p = flash_mix_power(volume_m3=5.0, G_value=900)
        self.assertGreater(p, 0)

    def test_bigger_volume_more_power(self):
        p1 = flash_mix_power(2.0, 600)
        p2 = flash_mix_power(10.0, 600)
        self.assertGreater(p2, p1)


class TestRunCoagulation(unittest.TestCase):
    def test_returns_treatment_result(self):
        s = _make_sample()
        result = run_coagulation(s, dose_mg_l=30.0, flow_rate_m3h=500)
        self.assertEqual(result.stage, TreatmentStage.COAGULATION)
        self.assertLess(result.outlet.turbidity, s.turbidity)
        self.assertGreater(len(result.chemicals_used), 0)


if __name__ == "__main__":
    unittest.main()
