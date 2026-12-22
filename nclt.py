"""Fetch and inspect the University of Michigan NCLT 2013-01-10 session."""
import csv
import gzip
import io
import math
import subprocess
import tarfile
import tempfile
from pathlib import Path

BASE = "https://s3.us-east-2.amazonaws.com/nclt.perl.engin.umich.edu/"
SENSORS = "sensor_data/2013-01-10_sen.tar.gz"
REFERENCE = "ground_truth/groundtruth_2013-01-10.csv"


def fetch(folder, key):
    target = folder / Path(key).name
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=folder) as tmp:
            subprocess.run(["curl", "-fSL", "--retry", "2", "--connect-timeout", "15",
                            "-o", tmp.name, BASE + key], check=True)
            target.hardlink_to(tmp.name)
    print(target, target.stat().st_size, "bytes")
    return target


def inspect_csv(stream, name, width):
    previous = None
    repeats = backwards = nonfinite = 0
    count = 0
    for count, row in enumerate(csv.reader(stream, strict=True), 1):
        if len(row) != width or not row[0].strip().isdecimal():
            raise ValueError(f"{name} row {count}: expected timestamp and {width-1} fields")
        stamp = int(row[0])
        if previous is None:
            first = stamp
        else:
            repeats += stamp == previous
            backwards += stamp < previous
        previous = stamp
        nonfinite += not all(math.isfinite(float(x)) for x in row[1:])
    if count < 2:
        raise ValueError(f"{name}: too few samples")
    print(f"{name}: {count} rows, {width} columns, {(previous-first)/1e6:.3f} s, "
          f"{repeats} repeated timestamps, {backwards} backwards, {nonfinite} nonfinite rows")
    return first, previous


def inspect_session(archive, reference):
    with gzip.open(archive) as stream:
        while stream.read(1024 * 1024):
            pass
    with tarfile.open(archive, "r:gz") as bundle:
        files = [m for m in bundle if m.isfile() and m.name.endswith(".csv")]
        print("Sensor CSVs:", ", ".join(m.name for m in files))
        imu = [m for m in files if Path(m.name).name == "ms25.csv"]
        if len(imu) != 1:
            raise ValueError("expected one ms25.csv")
        with io.TextIOWrapper(bundle.extractfile(imu[0])) as stream:
            a, b = inspect_csv(stream, "ms25.csv", 10)
    with reference.open() as stream:
        c, d = inspect_csv(stream, reference.name, 7)
    overlap = min(b, d) - max(a, c)
    if overlap <= 0:
        raise ValueError("no overlapping time span")
    print(f"Overlap of first-to-last intervals: {overlap/1e6:.3f} s")


if __name__ == "__main__":
    folder = Path("data/nclt/2013-01-10")
    folder.mkdir(parents=True, exist_ok=True)
    try:
        inspect_session(fetch(folder, SENSORS), fetch(folder, REFERENCE))
    except (OSError, EOFError, tarfile.TarError, csv.Error, ValueError,
            subprocess.CalledProcessError) as error:
        raise SystemExit(f"NCLT import failed: {error}")
