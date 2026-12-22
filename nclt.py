"""Fetch and inspect University of Michigan NCLT sessions."""
import argparse
import csv
from datetime import date
import gzip
import io
import math
import subprocess
import tarfile
import tempfile
from pathlib import Path

BASE = "https://s3.us-east-2.amazonaws.com/nclt.perl.engin.umich.edu/"
OPTIONAL = {"gps.csv": 8, "gps_rtk.csv": 8, "kvh.csv": 2}


def fetch(folder, key):
    target = folder / Path(key).name
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=folder) as tmp:
            subprocess.run(["curl", "-fSL", "--retry", "2", "--connect-timeout", "15",
                            "-o", tmp.name, BASE + key], check=True)
            target.hardlink_to(tmp.name)
    print(target, target.stat().st_size, "bytes")
    return target


def inspect_csv(stream, name, width, summaries=None):
    previous = None
    repeats = backwards = nonfinite = 0
    count = 0
    missing = [0] * (width - 1)
    largest = None
    for count, row in enumerate(csv.reader(stream, strict=True), 1):
        if len(row) != width or not row[0].strip().isdecimal():
            raise ValueError(f"{name} row {count}: expected timestamp and {width-1} fields")
        stamp = int(row[0])
        if previous is None:
            first = stamp
        else:
            repeats += stamp == previous
            backwards += stamp < previous
            if largest is None or stamp - previous > largest:
                largest = stamp - previous
                gap_start = previous - first
        previous = stamp
        bad = False
        for index, value in enumerate(row[1:]):
            if not math.isfinite(float(value)):
                missing[index] += 1
                bad = True
        nonfinite += bad
    if count < 2:
        raise ValueError(f"{name}: too few samples")
    print(f"{name}: {count} rows, {width} columns, {(previous-first)/1e6:.3f} s, "
          f"{repeats} repeated timestamps, {backwards} backwards, {nonfinite} nonfinite rows")
    print(f"  longest step {largest/1000:.3f} ms at +{gap_start/1e6:.3f} s")
    if any(missing):
        print("  nonfinite counts by CSV column (1-based):",
              {i: n for i, n in enumerate(missing, 2) if n})
    if summaries is not None:
        summaries.append(dict(name=name, rows=count, nonfinite=nonfinite,
                              duration_us=previous-first, max_step_us=largest,
                              repeats=repeats, backwards=backwards,
                              columns={i: n for i, n in enumerate(missing, 2) if n}))
    return first, previous


def inspect_session(archive, reference):
    summaries = []
    with gzip.open(archive) as stream:
        while stream.read(1024 * 1024):
            pass
    with tarfile.open(archive, "r:gz") as bundle:
        files = [m for m in bundle if m.isfile() and m.name.endswith(".csv")]
        print("Sensor CSVs:", ", ".join(m.name for m in files))
        imu = [m for m in files if Path(m.name).name == "ms25.csv"]
        if len(imu) != 1:
            raise ValueError("expected one ms25.csv")
        for member in files:
            name = Path(member.name).name
            if name == "ms25.csv" or name in OPTIONAL:
                with io.TextIOWrapper(bundle.extractfile(member)) as stream:
                    bounds = inspect_csv(stream, name, OPTIONAL.get(name, 10), summaries)
                if name == "ms25.csv":
                    a, b = bounds
    with reference.open() as stream:
        c, d = inspect_csv(stream, reference.name, 7, summaries)
    overlap = min(b, d) - max(a, c)
    if overlap <= 0:
        raise ValueError("no overlapping time span")
    print(f"Overlap of first-to-last intervals: {overlap/1e6:.3f} s")
    return summaries


def run_session(session):
    folder = Path("data/nclt") / session
    folder.mkdir(parents=True, exist_ok=True)
    archive = fetch(folder, f"sensor_data/{session}_sen.tar.gz")
    reference = fetch(folder, f"ground_truth/groundtruth_{session}.csv")
    inspect_session(archive, reference)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sessions", nargs="*", type=date.fromisoformat, metavar="YYYY-MM-DD")
    args = parser.parse_args()
    try:
        for session in args.sessions or [date(2013, 1, 10)]:
            run_session(session.isoformat())
    except (OSError, EOFError, tarfile.TarError, csv.Error, ValueError,
            subprocess.CalledProcessError) as error:
        raise SystemExit(f"NCLT import failed: {error}")
