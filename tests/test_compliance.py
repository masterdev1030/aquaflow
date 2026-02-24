import unittest
from datetime import datetime
from aquaflow.core.models import WaterSample
from aquaflow.core.enums import WaterSource
from aquaflow.quality.compliance import check_compliance, is_compliant


def _sample(**kw):
    defaults = dict(
        timestamp=datetime.now(), source=WaterSource.LAKE,
        ph=7.4, turbidity=0.2, temperature=16.0,
        chlorine_residual=0.5, fluoride=0.7,
        iron=0.1, manganese=0.02, tds=300,
        coliform_total=0, ecoli=0,
    )
    defaults.update(kw)
    return WaterSample(**defaults)


class TestCompliance(unittest.TestCase):
    def test_clean_sample_passes(self):
        s = _sample()
        violations = check_compliance(s, "EPA")
        self.assertEqual(len(violations), 0)

    def test_is_compliant_clean(self):
        self.assertTrue(is_compliant(_sample(), "EPA"))

    def test_high_turbidity_violation(self):
        s = _sample(turbidity=3.0)
        violations = check_compliance(s, "EPA")
        params = [v["parameter"] for v in violations]
        self.assertIn("turbidity", params)

    def test_coliform_violation(self):
        s = _sample(coliform_total=5)
        self.assertFalse(is_compliant(s, "EPA"))

    def test_who_standard(self):
        s = _sample(fluoride=2.0)
        violations = check_compliance(s, "WHO")
        params = [v["parameter"] for v in violations]
        self.assertIn("fluoride", params)


if __name__ == "__main__":
    unittest.main()
