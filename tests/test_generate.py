import tempfile
import unittest
from pathlib import Path

from rains import check, generate


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def fixture(self, scenario, seed=42):
        path = self.root / scenario
        generate(path, scenario, samples=9, seed=seed)
        return path

    def test_reproducible(self):
        path = self.fixture("regular")
        expected = path.read_bytes()
        path.unlink()
        self.assertEqual(self.fixture("regular").read_bytes(), expected)
        path.unlink()
        self.assertNotEqual(self.fixture("regular", 43).read_bytes(), expected)

    def test_regular(self):
        with self.fixture("regular").open() as stream:
            self.assertEqual(check(stream), dict(samples=9, channels=12, span_ns=80000000,
                                                 min_step_ns=10000000, max_step_ns=10000000))

    def test_gap_only_removes_middle_row(self):
        rows = self.fixture("regular").read_bytes().splitlines()
        gap = self.fixture("gap")
        self.assertEqual(gap.read_bytes().splitlines(), rows[:5] + rows[6:])
        with gap.open() as stream:
            self.assertEqual(check(stream)["max_step_ns"], 20000000)

    def test_invalid_fixtures(self):
        for scenario, field in [("duplicate", "time_ns"), ("missing", "accel_6")]:
            with self.subTest(scenario=scenario), self.fixture(scenario).open() as stream:
                with self.assertRaisesRegex(ValueError, f"line 6: {field}"):
                    check(stream)

    def test_no_overwrite(self):
        path = self.fixture("regular")
        original = path.read_bytes()
        with self.assertRaises(FileExistsError):
            generate(path)
        self.assertEqual(path.read_bytes(), original)

    def test_bad_parameters_leave_no_file(self):
        path = self.root / "invalid"
        for options in [dict(samples=2), dict(scenario="typo")]:
            with self.assertRaises(ValueError):
                generate(path, **options)
            self.assertFalse(path.exists())
