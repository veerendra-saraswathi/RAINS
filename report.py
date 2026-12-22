"""Create an offline HTML report from cached NCLT sessions."""
import argparse
import csv
import tarfile
from datetime import date
from html import escape
from pathlib import Path

from nclt import inspect_session

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RAINS · Recording quality</title>
<style>
body{margin:4vw auto;padding:0 4vw;max-width:1120px;background:#f4f7fa;color:#162e43;
font:16px/1.5 system-ui;font-variant-numeric:tabular-nums}
header{color:#08665f;letter-spacing:.14em;font-weight:700}h1{margin:.2em 0}
section{overflow:auto;background:white;border:1px solid #dce3ea;border-radius:12px}
table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right}
th,td{padding:12px;border-bottom:1px solid #e6ebef}th{font-size:14px}
th:first-child{text-align:left}a{color:#08665f}
div{height:6px;background:#edf1f4;border-radius:5px;overflow:hidden;margin-top:4px}
i{display:block;height:100%;background:#ba4a18}
small{display:block;color:#445568}footer{margin-top:32px}
</style><body><header>RAINS / NCLT</header><h1>Recording quality</h1>
<p>Orange bars show the percentage of rows with at least one NaN or infinite value.
Column numbers start at 1 and include the timestamp. A row can appear in several column counts.</p>
"""


def render(sessions):
    parts = [PAGE]
    for session, streams in sessions:
        parts.append(f'<h2>{escape(session)} · {sum(s["rows"] for s in streams):,} rows</h2>')
        parts.append("""<section><table><thead><tr><th>Stream</th><th>Rows</th>
<th>Span (s)</th><th>Max step (ms)</th><th>Repeated / backwards</th>
<th>Nonfinite rows</th></tr></thead><tbody>""")
        for s in sorted(streams, key=lambda item: item["name"]):
            pct = 100 * s["nonfinite"] / s["rows"]
            cols = " · ".join(f"Col {k} = {v:,}" for k, v in s["columns"].items())
            parts.append(f"""<tr><th scope="row">{escape(s['name'])}</th>
<td>{s['rows']:,}</td><td>{s['duration_us']/1e6:,.3f}</td>
<td>{s['max_step_us']/1000:,.3f}</td><td>{s['repeats']} / {s['backwards']}</td>
<td>{s['nonfinite']:,} ({pct:.2f}%)<div><i style="width:{pct:.5f}%"></i></div>
<small>{cols}</small></td></tr>""")
        parts.append("</tbody></table></section>")
    parts.append("""<footer>Counts describe file completeness and timing only.
They do not measure positioning accuracy or prove a sensor failure.
<p>Source: <a href="https://robots.engin.umich.edu/nclt/">University of Michigan NCLT</a>,
Carlevaris-Bianco, Ushani &amp; Eustice (2016).</p></footer></body></html>""")
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dates", type=date.fromisoformat, nargs="+")
    parser.add_argument("--root", type=Path, default=Path("data/nclt"))
    args = parser.parse_args()
    sessions = []
    for day in sorted(set(args.dates)):
        folder = args.root / str(day)
        streams = inspect_session(folder / f"{day}_sen.tar.gz", folder / f"groundtruth_{day}.csv")
        sessions.append((str(day), streams))
    output = Path("nclt-report.html")
    output.write_text(render(sessions), encoding="utf-8")
    print(output.resolve())


if __name__ == "__main__":
    try:
        main()
    except (OSError, EOFError, tarfile.TarError, csv.Error, ValueError) as error:
        raise SystemExit(f"Report failed: {error}")
