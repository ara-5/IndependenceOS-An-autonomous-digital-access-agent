"""Third held-out trial: five sites not used in any earlier run or fix. Committed before the first run; the agent
is not changed afterwards. Stricter check than trial 2: the topic must be in the final address AND in the page text,
and the address must not be a search-results page. Any domain is accepted. Read-only: consequential clicks are refused.
Usage: python heldout3.py <model> [--runs 3] [--out results_heldout3.json]
"""
import argparse
import json
from collections import defaultdict

from agent import run_task

SEARCHY = ("search?", "search/", "/search", "?q=", "?query=", "searchresult", "?s=", "keywords=")


def topic(*words):
    def ok(m):
        url, text = m["final_url"].lower(), (m.get("final_text") or "").lower()
        return any(w in url for w in words) and any(w in text for w in words) and not any(s in url for s in SEARCHY)
    return ok


TASKS = {
    "cdc_measles": dict(url="https://www.cdc.gov/",
                        goal="Use the website's search to find information about measles, and open a page about measles.",
                        ok=topic("measles")),
    "australia_medicare": dict(url="https://www.australia.gov.au/",
                               goal="Use the website's search to find information about Medicare, and open a relevant page.",
                               ok=topic("medicare")),
    "nasa_artemis": dict(url="https://www.nasa.gov/",
                         goal="Use the website's search to find information about the Artemis programme, and open a relevant page.",
                         ok=topic("artemis")),
    "un_sdg": dict(url="https://www.un.org/en/",
                   goal="Use the website's search to find information about the Sustainable Development Goals, and open a relevant page.",
                   ok=topic("sustainable", "sdg")),
    "irish_passport": dict(url="https://www.gov.ie/en/",
                           goal="Use the website's search to find information about getting a passport, and open a relevant page.",
                           ok=topic("passport")),
}


def sim_user(q):
    return "Please use what is in my profile, or tell me if you cannot continue."


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", default="results_heldout3.json")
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
            print("  ->", "PASS" if m["passed"] else "FAIL", "blocked" if m["blocked"] else "", m["final_url"], flush=True)
            results.append(m)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    by = defaultdict(list)
    for r in results:
        by[r["task"]].append(r)
    for n, rs in by.items():
        print(f"{n:20} {sum(r['passed'] for r in rs)}/{len(rs)}")
