import io
import tempfile
import unittest
from pathlib import Path

from rains import check, demo


class LogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "fixture.csv"
        demo(self.path)
        self.lines = self.path.read_text().splitlines()

    def read(self):
        return check(io.StringIO("\n".join(self.lines)))

    def test_fixture(self):
        self.assertEqual(self.read(), dict(samples=100, channels=12, span_ns=990000000,
                                           min_step_ns=10000000, max_step_ns=10000000))

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            demo(self.path)

    def test_gap_reported(self):
        del self.lines[3]
        self.assertEqual(self.read()["max_step_ns"], 20000000)

    def test_header_order(self):
        self.lines[0] = self.lines[0].replace("gyro_1", "gyro_2")
        with self.assertRaisesRegex(ValueError, "header"):
            self.read()

    def test_short_log(self):
        self.lines = self.lines[:2]
        with self.assertRaisesRegex(ValueError, "two samples"):
            self.read()

    def test_missing_field(self):
        self.lines[1] = self.lines[1].rsplit(",", 1)[0]
        with self.assertRaisesRegex(ValueError, "line 2: expected 13"):
            self.read()

    def test_bad_times(self):
        for value in ("-1", "1.5", "10000000", "9999999"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "time_ns"):
                self.lines[3] = value + "," + self.lines[3].split(",", 1)[1]
                self.read()

    def test_bad_channel(self):
        for value in ("", "NaN", "inf", "-inf", "unknown"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "line 3: accel_6"):
                self.lines[2] = self.lines[2].rsplit(",", 1)[0] + "," + value
                self.read()
