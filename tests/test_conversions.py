import unittest
from aquaflow.utils.conversions import (
    mgL_to_kgm3, gpm_to_m3h, m3h_to_gpm,
    celsius_to_fahrenheit, fahrenheit_to_celsius,
    mgd_to_m3d, psi_to_kpa, grains_to_mgL,
)


class TestConversions(unittest.TestCase):
    def test_mg_to_kg(self):
        self.assertAlmostEqual(mgL_to_kgm3(1000), 1.0)
        self.assertAlmostEqual(mgL_to_kgm3(0), 0.0)

    def test_gpm_roundtrip(self):
        gpm = 100
        m3h = gpm_to_m3h(gpm)
        back = m3h_to_gpm(m3h)
        self.assertAlmostEqual(back, gpm, places=2)

    def test_temperature(self):
        self.assertAlmostEqual(celsius_to_fahrenheit(0), 32)
        self.assertAlmostEqual(celsius_to_fahrenheit(100), 212)
        self.assertAlmostEqual(fahrenheit_to_celsius(212), 100)

    def test_mgd(self):
        m3d = mgd_to_m3d(1.0)
        self.assertAlmostEqual(m3d, 3785.41, places=0)

    def test_psi(self):
        kpa = psi_to_kpa(14.696)
        self.assertAlmostEqual(kpa, 101.325, places=0)

    def test_grains(self):
        mg = grains_to_mgL(1.0)
        self.assertAlmostEqual(mg, 17.118, places=2)


if __name__ == "__main__":
    unittest.main()
