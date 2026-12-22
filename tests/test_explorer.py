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
