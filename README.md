# RAINS

Redundant Aided Inertial Navigation System

## Milestone 1 — Offline log validation

Run with Python 3.10+ using only the standard library.

```sh
python3 -m unittest discover -s tests -v
folder=$(mktemp -d)
python3 rains.py demo "$folder/sample.csv"
python3 rains.py check "$folder/sample.csv"
```

The demo writes 100 artificial rows spaced 10 ms apart. The first and last
timestamps are 990 ms apart. The values exercise the parser and have no
physical interpretation. Existing files are never overwritten by demo.

## Provisional CSV format

One synchronized sample per row. Use UTF-8 with this exact header.

```csv
time_ns,gyro_1,gyro_2,gyro_3,gyro_4,gyro_5,gyro_6,accel_1,accel_2,accel_3,accel_4,accel_5,accel_6
```

Use nonnegative integer nanoseconds, strictly increasing. The six angular
rate fields (rad/s) and six acceleration fields (m/s²) must be finite numbers.
The units are a proposed convention and cannot be verified from this CSV.
Channel numbers are identifiers with no assumed mounting geometry.

Check requires at least two samples. Success returns JSON with sample count,
channel count, elapsed time and the shortest and longest intervals. Uneven
spacing is reported and allowed. Data errors exit with status 1 and print
the first issue to stderr. A valid file says nothing about sensor health,
navigation accuracy or fault isolation. Keep real datasets outside Git.
