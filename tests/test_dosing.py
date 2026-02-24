import unittest
from aquaflow.chemical.dosing import feed_rate, prepare_solution, dilution_volume


class TestFeedRate(unittest.TestCase):
    def test_basic(self):
        # 30 mg/L at 100 m3/h with 10% solution
        rate = feed_rate(30, 100, solution_pct=10)
        self.assertGreater(rate, 0)

    def test_zero_dose(self):
        rate = feed_rate(0, 100)
        self.assertEqual(rate, 0)

    def test_higher_flow_more_feed(self):
        r1 = feed_rate(20, 100)
        r2 = feed_rate(20, 500)
        self.assertGreater(r2, r1)


class TestPrepareSolution(unittest.TestCase):
    def test_returns_positive_mass(self):
        result = prepare_solution("alum", target_conc_mg_l=50000, volume_liters=1000)
        self.assertGreater(result["mass_kg"], 0)


class TestDilution(unittest.TestCase):
    def test_c1v1_c2v2(self):
        result = dilution_volume(10, 50, 2)
        self.assertAlmostEqual(result["final_volume"], 250.0, places=1)


if __name__ == "__main__":
    unittest.main()
