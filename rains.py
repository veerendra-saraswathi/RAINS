"""Offline checks for a provisional, synchronized bench-log format."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

CHANNELS = [f"{kind}_{i}" for kind in ("gyro", "accel") for i in range(1, 7)]
HEADER = ["time_ns", *CHANNELS]


def demo(path):
    """Write a small deterministic parser fixture without overwriting user data."""
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(HEADER)
        for i in range(100):
            writer.writerow([i * 10_000_000, *[(i + j) / 1000 for j in range(12)]])


def check(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("expected header " + ",".join(HEADER))
    first = previous = shortest = longest = None
    count = 0
    for row in rows:
        line = rows.line_num
        if len(row) != len(HEADER):
            raise ValueError(f"line {line}: expected {len(HEADER)} fields, got {len(row)}")
        if not row[0].isascii() or not row[0].isdecimal():
            raise ValueError(f"line {line}: time_ns must be a nonnegative integer")
        stamp = int(row[0])
        if previous is None:
            first = stamp
        else:
            delta = stamp - previous
            if delta <= 0:
                raise ValueError(f"line {line}: time_ns must increase strictly")
            shortest = delta if shortest is None else min(shortest, delta)
            longest = delta if longest is None else max(longest, delta)
        for name, raw in zip(CHANNELS, row[1:]):
            try:
                valid = math.isfinite(float(raw))
            except ValueError:
                valid = False
            if not valid:
                raise ValueError(f"line {line}: {name} must be finite and numeric")
        previous = stamp
        count += 1
    if count < 2:
        raise ValueError("expected at least two samples")
    return dict(samples=count, channels=len(CHANNELS), span_ns=previous - first,
                min_step_ns=shortest, max_step_ns=longest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["demo", "check"])
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "demo":
            demo(args.path)
        else:
            with args.path.open(newline="", encoding="utf-8-sig") as stream:
                print(json.dumps(check(stream), indent=2))
    except (OSError, ValueError, csv.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
