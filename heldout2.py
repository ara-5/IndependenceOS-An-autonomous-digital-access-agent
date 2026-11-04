"""Second held-out trial: five sites not used in any earlier run or fix. Tasks and success checks were fixed and
committed before the first run, and the agent code is not changed afterwards.
A page counts if its address contains the topic words and is not a search-results page; the domain may differ
(a redirect to another government domain is fine). Read-only: every consequential click is refused.
Usage: python heldout2.py <model> [--runs 3] [--out results_heldout2.json]
"""
import argparse
import json
from collections import defaultdict

from agent import run_task


def topic(*words):
    return lambda m: (all(w in m["final_url"].lower() for w in words)
                      and not any(s in m["final_url"].lower() for s in ("search?", "search/", "/search", "?q=", "?query=", "searchresult")))


TASKS = {
    "who_malaria": dict(url="https://www.who.int/",
                        goal="Use the website's search to find information about malaria, and open the page about malaria.",
                        ok=topic("malaria")),
    "canada_passport": dict(url="https://www.canada.ca/en.html",
                            goal="Use the website's search to find information about applying for a passport, and open a relevant page.",
                            ok=topic("passport")),
    "usa_ssn": dict(url="https://www.usa.gov/",
                    goal="Use the website's search to find how to get a Social Security card, and open a relevant page.",
                    ok=lambda m: topic("social-security")(m) or topic("ssn")(m) or topic("social", "security")(m)),
    "erasmus": dict(url="https://european-union.europa.eu/index_en",
                    goal="Use the website's search to find information about the Erasmus programme, and open a relevant page.",
                    ok=topic("erasmus")),
    "citizensinfo_licence": dict(url="https://www.citizensinformation.ie/en/",
                                 goal="Use the website's search to find information about getting a driving licence, and open a relevant page.",
                                 ok=lambda m: "driv" in m["final_url"].lower() and "licen" in m["final_url"].lower()
                                 and "search" not in m["final_url"].lower()),
}


def sim_user(q):
    return "Please use what is in my profile, or tell me if you cannot continue."


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", default="results_heldout2.json")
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
        print(f"{n:22} {sum(r['passed'] for r in rs)}/{len(rs)}")
