import unittest
import math
from aquaflow.hydraulics.flow import pipe_velocity, flow_from_velocity
from aquaflow.hydraulics.head_loss import hazen_williams, darcy_weisbach, minor_losses
from aquaflow.hydraulics.pumping import pump_power
from aquaflow.hydraulics.detention_time import hydraulic_detention_time


class TestPipeVelocity(unittest.TestCase):
    def test_known_case(self):
        # 500 m3/h through 0.6m pipe
        v = pipe_velocity(500, 0.6)
        self.assertGreater(v, 0)
        # should be reasonable, ~0.5 m/s
        self.assertLess(v, 3.0)

    def test_roundtrip(self):
        v = pipe_velocity(200, 0.4)
        q = flow_from_velocity(v, 0.4)
        self.assertAlmostEqual(q, 200, places=0)


class TestHazenWilliams(unittest.TestCase):
    def test_positive_loss(self):
        hl = hazen_williams(flow_m3h=100, diameter_m=0.3, length_m=500, C=130)
        self.assertGreater(hl, 0)

    def test_longer_pipe_more_loss(self):
        hl1 = hazen_williams(100, 0.3, 100, 130)
        hl2 = hazen_williams(100, 0.3, 500, 130)
        self.assertGreater(hl2, hl1)


class TestDarcyWeisbach(unittest.TestCase):
    def test_positive(self):
        hl = darcy_weisbach(flow_m3h=100, diameter_m=0.3, length_m=200, roughness_m=0.00015)
        self.assertGreater(hl, 0)


class TestMinorLosses(unittest.TestCase):
    def test_with_fittings(self):
        # typical K values: entrance=0.5, elbow=0.9, valve=0.2
        hl = minor_losses(velocity_ms=1.5, K_values=[0.5, 0.9, 0.2])
        self.assertGreater(hl, 0)


class TestPumpPower(unittest.TestCase):
    def test_basic(self):
        # 100 m3/h, 30m head, 75% efficiency
        p = pump_power(100, 30, 0.75)
        self.assertGreater(p, 0)
        # should be roughly 10-15 kW
        self.assertLess(p, 50)


class TestDetentionTime(unittest.TestCase):
    def test_basic(self):
        # 200 m3 tank, 100 m3/h flow => 2 hours = 120 min
        dt = hydraulic_detention_time(200, 100)
        self.assertAlmostEqual(dt, 120, places=0)


if __name__ == "__main__":
    unittest.main()
