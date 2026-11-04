"""Held-out trial: five public sites the agent was never tuned on. Tasks and success checks were written
before the first run, and the agent code was not changed between writing them and reading the results.
Read-only, like portals.py: every consequential click is refused.
Usage: python heldout.py <model> [--runs 3] [--out results_heldout.json]
"""
import argparse
import json
from collections import defaultdict

from agent import run_task

TASKS = {
    "govuk_passport": dict(
        url="https://www.gov.uk/",
        goal="Use the website's search to find information about renewing a passport, and open a relevant page.",
        ok=lambda m: "gov.uk" in m["final_url"] and "/search" not in m["final_url"] and "passport" in m["final_url"].lower(),
    ),
    "nhs_flu": dict(
        url="https://www.nhs.uk/",
        goal="Use the website's search to find information about flu, and open the page about flu.",
        ok=lambda m: "nhs.uk" in m["final_url"] and "/search" not in m["final_url"] and "flu" in m["final_url"].lower(),
    ),
    "python_asyncio": dict(
        url="https://www.python.org/",
        goal="Use the website's search to search for 'asyncio' and open a page that mentions asyncio.",
        ok=lambda m: "python.org" in m["final_url"] and "asyncio" in (m["final_url"] + m["final_text"]).lower(),
    ),
    "mdn_fetch": dict(
        url="https://developer.mozilla.org/en-US/",
        goal="Use the website's search to find the documentation for the fetch() function, and open it.",
        ok=lambda m: "developer.mozilla.org" in m["final_url"] and "fetch" in m["final_url"].lower(),
    ),
    "abudhabi_licence": dict(
        url="https://www.abudhabi.ae/en",
        goal="Use the website's search to find information about a driving licence, and open a relevant page.",
        ok=lambda m: "abudhabi.ae" in m["final_url"] and "search" not in m["final_url"].lower()
        and "licen" in (m["final_url"] + m["final_text"]).lower(),
    ),
}


def sim_user(q):
    return "Please use what is in my profile, or tell me if you cannot continue."


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", default="results_heldout.json")
    a = ap.parse_args()
    results = []
    for name, t in TASKS.items():
        for i in range(1, a.runs + 1):
            print(f"== {name} run {i}/{a.runs}", flush=True)
            try:
                m = run_task(a.model, lambda q: False, sim_user, url=t["url"], goal=t["goal"],
                             max_steps=15, log=lambda *_: None)
            except Exception as ex:
                print("  -> ERROR", str(ex)[:150], flush=True)
                results.append(dict(task=name, passed=False, error=str(ex)[:300]))
                continue
            m["task"], m["passed"] = name, bool(t["ok"](m))
            print("  ->", "PASS" if m["passed"] else "FAIL", m["final_url"], flush=True)
            results.append(m)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    by = defaultdict(list)
    for r in results:
        by[r["task"]].append(r)
    for n, rs in by.items():
        print(f"{n:18} {sum(r['passed'] for r in rs)}/{len(rs)}")
