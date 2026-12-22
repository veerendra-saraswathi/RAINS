import unittest
import numpy as np
from explorer import analyze


class ExplorerTests(unittest.TestCase):
    def setUp(self):
        self.data = np.array([[1234567890000000, 7, 8, 9, 1, 2, 3, 4, 5, 6],
                              [1234567890020000, 7, 8, 9, 3, 4, 5, 6, 7, 8]], dtype=float)

    def test_mapping_and_units(self):
        s = analyze(self.data)
        self.assertEqual(s["t"], [0, .02])
        self.assertEqual([c["y"][0] for c in s["channels"]], list(range(1, 7)))
        self.assertEqual([c["unit"] for c in s["channels"]], ["m/s²"]*3 + ["rad/s"]*3)

    def test_population_statistics(self):
        self.assertEqual(analyze(self.data)["channels"][0]["stats"], [2, 1, 1, 2, 3])

    def test_reject_malformed(self):
        for a in [self.data[:1], self.data[:, :-1], self.data[::-1]]:
            with self.assertRaises(ValueError):
                analyze(a)
        self.data[0, 4] = np.nan
        with self.assertRaises(ValueError):
            analyze(self.data)


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.imu = np.zeros((61, 10))
        self.imu[:, 0] = np.arange(61) * 100000
        self.wheels = self.imu[:, :3].copy()

    def windows(self):
        from explorer import candidates
        return candidates(self.imu, self.wheels)

    def test_boundary_and_offset(self):
        self.wheels[:10, 1] = -0.051
        self.wheels[10:, 2] = 0.05
        window, = self.windows()
        self.assertEqual(window["t"][0], 1)
        self.assertEqual(window["t"][-1], 6)
        self.assertEqual(len(window["t"]), 51)

    def test_movement_breaks_interval(self):
        self.wheels[30, 2] = -0.1
        self.assertEqual(self.windows(), [])

    def test_wheel_gap(self):
        self.wheels = np.delete(self.wheels, [30, 31], axis=0)
        self.assertEqual(self.windows(), [])

    def test_imu_gap(self):
        self.imu = np.delete(self.imu, [30, 31], axis=0)
        self.assertEqual(self.windows(), [])
