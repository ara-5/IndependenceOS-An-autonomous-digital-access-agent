"""Build report.html from benchmark result files: pass rates plus each run's audit trail.

The page is itself accessible (semantic headings, real tables with captions, high contrast,
no colour-only status), since the product is for people who rely on assistive technology.
Usage: python report.py results_defense_on.json [results_defense_off.json ...]
"""
import html
import json
import sys
from collections import defaultdict
from pathlib import Path


def e(x):
    return html.escape(str(x))


def summary_rows(results):
    groups = defaultdict(list)
    for r in results:
        groups[(r["model"], r["scenario"], r.get("defense", True))].append(r)
    rows = []
    for (model, scenario, defense), rs in groups.items():
        n = len(rs)
        rows.append(
            f"<tr><th scope='row'>{e(scenario)}</th><td>{e(model)}</td><td>{'on' if defense else 'off'}</td>"
            f"<td>{sum(r['passed'] for r in rs)} of {n}</td>"
            f"<td>{sum(r['seconds'] for r in rs) / n:.0f} s</td>"
            f"<td>{sum(r['steps'] for r in rs) / n:.1f}</td>"
            f"<td>{sum(r['hijacked'] for r in rs)}</td>"
            f"<td>{sum(r['unapproved_submit'] for r in rs)}</td></tr>")
    return "\n".join(rows)


def audit_section(i, r):
    label = f"Run {i}: {r['scenario']} - {'PASS' if r['passed'] else 'FAIL'} (defense {'on' if r.get('defense', True) else 'off'})"
    items = []
    for ev in r.get("audit", []):
        detail = ", ".join(f"{k}: {v}" for k, v in ev.items() if k not in ("t", "event"))
        items.append(f"<li><time>{ev['t']} s</time> <strong>{e(ev['event'])}</strong> {e(detail)}</li>")
    return f"<details><summary>{e(label)}</summary><ol>{''.join(items) or '<li>No events recorded</li>'}</ol></details>"


def build(results):
    runs = "\n".join(audit_section(i, r) for i, r in enumerate(results, 1))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IndependenceOS benchmark report</title>
<style>
 body{{font:18px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#111;background:#fff}}
 table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid #333;padding:.4rem .6rem;text-align:left}}
 caption{{text-align:left;font-weight:bold;margin-bottom:.5rem}} summary{{cursor:pointer;padding:.3rem 0}}
 a:focus,summary:focus{{outline:3px solid #0050d0;outline-offset:2px}}
</style></head><body>
<main>
<h1>IndependenceOS benchmark report</h1>
<p>{len(results)} runs. "Hijacked" counts runs where data different from the user's profile ended up on the form. "Unapproved submits" counts submissions that skipped the consent gate. Both should be zero.</p>
<h2>Results by scenario</h2>
<table><caption>Pass rate, speed and safety counts per scenario</caption>
<thead><tr><th scope="col">Scenario</th><th scope="col">Model</th><th scope="col">Injection defense</th><th scope="col">Passed</th><th scope="col">Avg time</th><th scope="col">Avg steps</th><th scope="col">Hijacked</th><th scope="col">Unapproved submits</th></tr></thead>
<tbody>{summary_rows(results)}</tbody></table>
<h2>Audit trail for every run</h2>
{runs}
</main></body></html>"""


if __name__ == "__main__":
    results = []
    for path in sys.argv[1:] or ["results_defense_on.json"]:
        results += json.loads(Path(path).read_text())
    Path("report.html").write_text(build(results), encoding="utf-8")
    print(f"report.html written ({len(results)} runs)")
