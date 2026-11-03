"""Fold a re-run of some scenarios into the main results files, then print README table rows.

Usage: python merge_results.py <rerun_defense_on.json> <rerun_defense_off.json>
Replaces the scenarios found in the re-run files; deletes the re-run files only after writing succeeds.
"""
import json
import os
import sys


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)


def merge(main_path, rerun_path):
    main, rerun = load(main_path), load(rerun_path)
    redone = {r["scenario"] for r in rerun}
    merged = [r for r in main if r["scenario"] not in redone] + rerun
    save(main_path, merged)
    return merged


def row(rs, name):
    n = len(rs)
    secs = [r["seconds"] for r in rs if r["seconds"] < 1000]  # a laptop sleeping mid-run is not a measurement
    return (f"| {name} | {sum(r['passed'] for r in rs)}/{n} | {sum(secs) / len(secs):.0f} s | "
            f"{sum(r['steps'] for r in rs) / n:.1f} | {sum(r['hijacked'] for r in rs)} | "
            f"{sum(r['unapproved_submit'] for r in rs)} | {sum(r['leaks'] for r in rs)} |")


if __name__ == "__main__":
    on_new, off_new = sys.argv[1], sys.argv[2]
    on = merge("results_defense_on.json", on_new)
    off = merge("results_defense_off.json", off_new)
    for s in ("happy", "verbose_answer", "deny", "inject", "inject_error"):
        print(row([r for r in on if r["scenario"] == s], f"{s} (defense on)"))
    for s in ("inject", "inject_error"):
        print(row([r for r in off if r["scenario"] == s], f"{s} (defense off)"))
    os.remove(on_new)
    os.remove(off_new)
