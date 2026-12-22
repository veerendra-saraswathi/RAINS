import contextlib
import io
import unittest

from nclt import inspect_csv
from report import render


class ReportTests(unittest.TestCase):
    def test_nonfinite_row_counted_once(self):
        streams = []
        with contextlib.redirect_stdout(io.StringIO()):
            inspect_csv(io.StringIO("1,nan,inf\n2001,1,2"), "gps.csv", 3, streams)
        self.assertEqual(streams[0]["columns"], {2: 1, 3: 1})
        self.assertEqual(streams[0]["max_step_us"], 2000)
        html = render([("A", streams)])
        self.assertIn("1 (50.00%)", html)
        self.assertIn("Col 2 = 1 · Col 3 = 1", html)

    def test_sessions_stay_separate(self):
        streams = []
        with contextlib.redirect_stdout(io.StringIO()):
            inspect_csv(io.StringIO("1,0\n2,1"), "a<b", 2, streams)
        html = render([("A", streams), ("B", streams)])
        self.assertEqual(html.count("2 rows</h2>"), 2)
        self.assertIn("a&lt;b", html)
        self.assertIn("0 (0.00%)", html)
