"""Build an offline explorer for cached NCLT MicroStrain logs."""
import argparse
from datetime import date
import json
from pathlib import Path
import tarfile

import numpy as np
from plotly.offline import get_plotlyjs


def analyze(data):
    if data.ndim != 2 or data.shape[1] != 10 or len(data) < 2:
        raise ValueError("Expected at least two 10-column ms25.csv rows")
    stamps = data[:, 0]
    if not np.isfinite(data[:, [0, 4, 5, 6, 7, 8, 9]]).all():
        raise ValueError("Nonfinite time or IMU reading")
    if (np.diff(stamps) <= 0).any() or (stamps % 1 != 0).any():
        raise ValueError("Expected increasing integer microseconds")
    channels = []
    for i, values in enumerate(data[:, 4:10].T):
        stats = [values.mean(), values.std(), values.min(), np.median(values), values.max()]
        channels.append(dict(label=("Accel " if i < 3 else "Gyro ") + "XYZ"[i % 3],
                             unit="m/s²" if i < 3 else "rad/s",
                             stats=[float(x) for x in stats], y=values.tolist()))
    return dict(t=((stamps - stamps[0]) / 1e6).tolist(), channels=channels)


def candidates(imu, wheels):
    """Screen on wheel readings only, keeping times relative to the full IMU log."""
    if wheels.ndim != 2 or wheels.shape[1] != 3 or not np.isfinite(wheels).all():
        raise ValueError("Expected finite wheel timestamps and two readings")
    delta = np.diff(wheels[:, 0])
    if (delta <= 0).any():
        raise ValueError("Wheel timestamps must increase")
    quiet = np.all(np.abs(wheels[:, 1:]) <= 0.05, axis=1)
    starts = np.flatnonzero(quiet & np.r_[True, ~quiet[:-1] | (delta > 250000)])
    ends = np.flatnonzero(quiet & np.r_[~quiet[1:] | (delta > 250000), True])
    windows = []
    for a, b in zip(starts, ends):
        if wheels[b, 0] - wheels[a, 0] < 5000000:
            continue
        lo = np.searchsorted(imu[:, 0], wheels[a, 0])
        hi = np.searchsorted(imu[:, 0], wheels[b, 0], side="right")
        part = imu[lo:hi]
        if (len(part) < 2 or part[-1, 0] - part[0, 0] < 5000000
                or np.diff(part[:, 0]).max() > 250000):
            continue
        window = analyze(part)
        window["t"] = ((part[:, 0] - imu[0, 0]) / 1e6).tolist()
        windows.append(window)
    return windows


def load(archive):
    with tarfile.open(archive, "r:gz") as bundle:
        members = [m for m in bundle if m.isfile() and Path(m.name).name == "ms25.csv"]
        if len(members) != 1:
            raise ValueError("Expected one ms25.csv")
        with bundle.extractfile(members[0]) as stream:
            imu = np.loadtxt(stream, delimiter=",", ndmin=2)
        result = analyze(imu)
        wheels = [m for m in bundle if m.isfile() and Path(m.name).name == "wheels.csv"]
        if len(wheels) > 1:
            raise ValueError("Ambiguous wheels.csv")
        result["windows"] = []
        result["hasWheels"] = bool(wheels)
        if wheels:
            with bundle.extractfile(wheels[0]) as stream:
                result["windows"] = candidates(imu, np.loadtxt(stream, delimiter=",", ndmin=2))
        return result


def build(sessions, output):
    template = Path(__file__).with_name("explorer.html").read_text(encoding="utf-8")
    payload = json.dumps(sessions, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    output.write_text(template.replace("/*DATA*/", payload).replace("/*PLOTLY*/", get_plotlyjs()),
                      encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dates", type=date.fromisoformat, nargs="+")
    parser.add_argument("--root", type=Path, default=Path("data/nclt"))
    args = parser.parse_args()
    sessions = {}
    for day in sorted(set(args.dates)):
        sessions[str(day)] = load(args.root / str(day) / f"{day}_sen.tar.gz")
        print(day, len(sessions[str(day)]["t"]), "samples")
    output = Path("imu-explorer.html")
    build(sessions, output)
    print(output.resolve())
