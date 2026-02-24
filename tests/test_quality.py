import unittest
from datetime import datetime
from aquaflow.core.models import WaterSample
from aquaflow.core.enums import WaterSource
from aquaflow.quality.analyzer import analyze_sample, calculate_wqi
from aquaflow.quality.parameters import classify_value, get_parameter_info


def _sample(**kw):
    defaults = dict(
        timestamp=datetime.now(), source=WaterSource.RESERVOIR,
        ph=7.0, turbidity=0.3, temperature=15.0,
        alkalinity=80, hardness=120, tds=250,
        chlorine_residual=0.5, fluoride=0.7,
        iron=0.05, manganese=0.02,
    )
    defaults.update(kw)
    return WaterSample(**defaults)


class TestClassifyValue(unittest.TestCase):
    def test_good_ph(self):
        result = classify_value("ph", 7.2)
        self.assertEqual(result, "good")

    def test_violation_turbidity(self):
        result = classify_value("turbidity", 5.0)
        self.assertIn(result, ("acceptable", "violation"))


class TestAnalyzeSample(unittest.TestCase):
    def test_clean_water(self):
        s = _sample()
        report = analyze_sample(s)
        self.assertIn("parameters", report)

    def test_bad_water(self):
        s = _sample(ph=5.0, turbidity=10.0, iron=1.5)
        report = analyze_sample(s, standard="WHO")
        self.assertGreater(len(report["violations"]), 0)


class TestWQI(unittest.TestCase):
    def test_good_water_high_score(self):
        s = _sample()
        wqi = calculate_wqi(s)
        self.assertGreater(wqi, 50)
        self.assertLessEqual(wqi, 100)

    def test_bad_water_lower_score(self):
        good = calculate_wqi(_sample())
        bad = calculate_wqi(_sample(turbidity=50, ph=5.5))
        self.assertGreater(good, bad)


class TestParameterInfo(unittest.TestCase):
    def test_known_param(self):
        info = get_parameter_info("ph")
        self.assertIsNotNone(info)

    def test_unknown_param(self):
        with self.assertRaises(KeyError):
            get_parameter_info("unobtanium")


if __name__ == "__main__":
    unittest.main()
