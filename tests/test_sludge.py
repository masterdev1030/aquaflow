import unittest
from aquaflow.sludge.production import alum_sludge_production, sludge_volume
from aquaflow.sludge.thickening import thickener_area, thickened_volume
from aquaflow.sludge.disposal import landfill_cost, annual_disposal_cost


class TestSludgeProduction(unittest.TestCase):
    def test_alum_sludge(self):
        # 30 mg/L alum, removing 40 NTU, at 5000 m3/day
        dry_kg = alum_sludge_production(30, 40, 5000)
        self.assertGreater(dry_kg, 0)

    def test_sludge_volume(self):
        vol = sludge_volume(dry_mass_kg=500, solids_pct=3)
        self.assertGreater(vol, 10)  # should be significant at 3%


class TestThickening(unittest.TestCase):
    def test_thickener_area(self):
        area = thickener_area(sludge_flow_m3h=2.0, solids_loading_rate=4.0)
        self.assertGreater(area, 0)

    def test_thickened_volume_reduces(self):
        v = thickened_volume(initial_volume_m3=100, initial_solids_pct=1, final_solids_pct=4)
        self.assertLess(v, 100)
        self.assertGreater(v, 0)


class TestDisposal(unittest.TestCase):
    def test_landfill_cost(self):
        cost = landfill_cost(wet_tonnes=10, distance_km=30)
        self.assertGreater(cost, 0)

    def test_annual_cost(self):
        cost = annual_disposal_cost(daily_volume_m3=20, method="landfill", unit_cost=50)
        self.assertGreater(cost, 0)


if __name__ == "__main__":
    unittest.main()
