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

## Milestone 2 — Reproducible synthetic logs

```sh
folder=$(mktemp -d)
python3 rains.py generate "$folder/gap.csv" --scenario gap --samples 1000 --seed 42
python3 rains.py check "$folder/gap.csv"
```

The default regular fixture has 1,000 rows at 10 ms intervals and seed 42.
Use at least three samples. With identical parameters and Python version,
reruns produce identical bytes. Use a new filename for each run.

| Scenario | Change at zero-based index samples // 2 | Expected check |
| --- | --- | --- |
| regular | None | Pass, 10 ms steps |
| gap | Drop one row | Pass, maximum step 20 ms, one fewer row |
| duplicate | Repeat the previous timestamp | Fail on time_ns |
| missing | Blank the last value | Fail on accel_6 |

All scenarios share the same underlying values for a given seed and length.
The independent uniform values use arbitrary ranges of ±0.001 rad/s and
±0.01 m/s². These are software test inputs only. They do not model gravity,
motion, sensor orientation or measured device performance.

## NCLT session inspection

From the project root run `python3 nclt.py` (Python 3.10+ and curl).
The two downloads stay in data/nclt/2013-01-10 and are reused on reruns.
The tool checks gzip integrity, lists CSVs and reads the IMU and reference
without unpacking the archive. Inspect the reported anomalies before using
the data. An overlapping time span does not establish synchronization.
NCLT timestamps are microseconds. Its single three-axis IMU uses a different
schema from the synthetic 12-channel logs. No channels are duplicated.

Source and license: [University of Michigan NCLT](https://robots.engin.umich.edu/nclt/),
Carlevaris-Bianco, Ushani and Eustice (2016). The reference is SLAM-derived.

Pass session dates to compare logs, e.g.
`python3 nclt.py 2013-01-10 2012-04-29`. Each uncached date downloads
both files. With no dates, only 2013-01-10 is inspected. The tool also
checks gps.csv, gps_rtk.csv and kvh.csv when present. Step offsets are
relative to each stream's first record. Column numbers include the timestamp.
Nonfinite fields and irregular sampling warrant inspection. Neither alone
establishes a sensor failure. Whole-session variation includes motion and
cannot be interpreted as stationary noise or bias.

## Offline quality report

Run `python3 report.py 2012-04-29 2013-01-10` from the checkout after
downloading both dates. On macOS use `open nclt-report.html`. Each run
replaces this generated report. Use `--root PATH` for a different cache.
The tool reads only local files. Rows are counted separately across
streams with different sampling rates. Max step is the largest interval
between consecutive timestamps in file order.

## Interactive IMU explorer

With Python 3.10+ and NumPy and Plotly installed, run from this checkout:

```sh
python3 explorer.py 2012-04-29 2013-01-10
open imu-explorer.html
```

If needed, install the optional visualization dependencies with
`python3 -m pip install numpy plotly` in a virtual environment.
The explorer tests also use these packages. The generated HTML embeds
the selected IMU data and Plotly locally. Keep it out of Git. Each run
replaces the generated file. Use --root to select a different NCLT cache.

The explorer uses ms25.csv columns 5–7 for acceleration and 8–10 for
angular rate (1-based). Each session starts at elapsed time zero.
Select a channel in the table and switch between time series and
distribution. Zooming leaves the full-session statistics unchanged.
Every sample has equal weight regardless of time interval. Population
standard deviation includes vehicle motion. No bias calibration is applied.

### Low-motion candidates

The Interval menu compares statistics from a selected interval with the
full recording's population standard deviation (Full SD). Chart times stay
relative to the start of the IMU log. Zooming alone does not recompute statistics.

The screen uses an exploratory threshold of 0.05 in the original wheels.csv
units for both absolute readings. Both the wheel run and the enclosed IMU
samples must span at least 5 seconds. Wheel gaps over 250 ms split a run.
An IMU gap over 250 ms excludes the candidate. The screen assumes a common
timestamp basis. It cannot exclude slow movement, vibration or wheel slip.
Use a verified stationary recording for noise or bias studies.
