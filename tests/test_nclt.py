import contextlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path

from nclt import inspect_session, inspect_csv


class NcltTests(unittest.TestCase):
    def test_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            archive = folder / "fixture.tar.gz"
            ref = folder / "ref.csv"
            ref.write_text("100,1,2,3,4,5,6\n1000100,1,2,3,4,5,6\n")
            data = b"100,1,2,3,4,5,6,7,8,9\n2000100,1,2,3,4,5,6,7,8,9\n"
            with tarfile.open(archive, "w:gz") as tar:
                entry = tarfile.TarInfo("session/ms25.csv")
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                inspect_session(archive, ref)
            self.assertIn("intervals: 1.000 s", out.getvalue())

    def test_invalid_rows(self):
        for data in ("", "time,value", "1,2,3", "1,xyz"):
            with self.assertRaises(ValueError):
                inspect_csv(io.StringIO(data), "demo", 2)

    def test_issues_reported(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            inspect_csv(io.StringIO("2,0\n2,nan\n1,0"), "demo", 2)
        self.assertIn("1 repeated timestamps, 1 backwards, 1 nonfinite", out.getvalue())

    def test_longest_step_and_missing_columns(self):
        data = "100,1,nan\n1100,inf,nan\n101100,1,0"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            inspect_csv(io.StringIO(data), "test", 3)
        self.assertIn("100.000 ms at +0.001 s", out.getvalue())
        self.assertIn("{2: 1, 3: 2}", out.getvalue())
