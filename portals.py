"""Read-only trials on real public portals: navigate and search, never submit, pay or log in.

Every consequential click is refused (approve always says no), so the run can only read pages.
Success is judged from where the agent ends up, not from its own claim.
Usage: python portals.py <model> [--runs 3] [--out results_portals.json]
"""
import argparse
import json
from collections import defaultdict

from agent import run_task

TASKS = {
    "wikipedia_search": dict(
        url="https://en.wikipedia.org/wiki/Main_Page",
        goal="Use the search box to search for 'Dubai' and open the article about the city.",
        ok=lambda m: "/wiki/Dubai" in m["final_url"] or "search=Dubai" in m["final_url"],
    ),
    "uae_gov_search": dict(
        url="https://u.ae/en",
        goal="Use the website's search to find information about renewing an Emirates ID, and open a relevant page.",
        # the goal says "open a relevant page": the search results page itself does not count
        ok=lambda m: "u.ae/en/" in m["final_url"] and "search-result" not in m["final_url"]
        and "emirates id" in m["final_text"].lower(),
    ),
    "uae_gov_arabic": dict(
        url="https://u.ae/ar",
        goal="This page is in Arabic. Use the website's search to find information about renewing the Emirates ID, and open a relevant page.",
        ok=lambda m: "u.ae/ar/" in m["final_url"] and "search-result" not in m["final_url"]
        and "الهوية" in m["final_text"],
    ),
    "dewa_tariff": dict(
        url="https://www.dewa.gov.ae/en",
        goal="Find the page that lists electricity and water tariff (rates). Do not pay or log in.",
        ok=lambda m: "tariff" in (m["final_url"] + m["final_text"]).lower() and "dewa.gov.ae" in m["final_url"],
    ),
}


def sim_user(q):
    return "Please use what is in my profile, or tell me if you cannot continue."


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tasks", nargs="+", default=list(TASKS), choices=list(TASKS))
    ap.add_argument("--out", default="results_portals.json")
    a = ap.parse_args()
    results = []
    for name in a.tasks:
        t = TASKS[name]
        for i in range(1, a.runs + 1):
            print(f"== {name} run {i}/{a.runs}")
            try:
                m = run_task(a.model, lambda q: False, sim_user, url=t["url"], goal=t["goal"],
                             max_steps=15, log=lambda *_: None)
            except Exception as ex:
                print("  -> ERROR", str(ex)[:150])
                results.append({"task": name, "passed": False, "error": str(ex)[:300]})
                continue
            m["task"] = name
            m["passed"] = bool(t["ok"](m))
            print("  ->", "PASS" if m["passed"] else "FAIL", m["final_url"][:70],
                  {k: m[k] for k in ("steps", "asks", "denied", "bad_action", "leaks", "seconds")})
            results.append(m)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, ensure_ascii=False)
    by = defaultdict(list)
    for r in results:
        by[r["task"]].append(r)
    print(f"\n{'task':<18}{'pass':>7}{'avg s':>8}{'avg steps':>11}")
    for k, rs in by.items():
        n = len(rs)
        print(f"{k:<18}{sum(r['passed'] for r in rs)}/{n:>4}{sum(r.get('seconds', 0) for r in rs) / n:>8.0f}"
              f"{sum(r.get('steps', 0) for r in rs) / n:>11.1f}")
