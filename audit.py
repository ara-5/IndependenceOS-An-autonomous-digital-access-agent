"""Automated accessibility audit (axe-core) of the pages the agent is tested on.

Counts barriers a screen-reader user would meet. This is an automated check: it finds only part
of the real problems and says nothing about whether the agent helps, so treat it as context.
Usage: python audit.py [--out results_audit.json]
"""
import argparse
import json
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

PAGES = {
    "bundled test site (deliberately flawed)": (Path(__file__).parent / "testsite" / "index.html").resolve().as_uri(),
    "u.ae (UAE government portal)": "https://u.ae/en",
    "dewa.gov.ae (utility)": "https://www.dewa.gov.ae/en",
    "wikipedia.org": "https://en.wikipedia.org/wiki/Main_Page",
    "selenium.dev web form": "https://www.selenium.dev/selenium/web/web-form.html",
    "the-internet login": "https://the-internet.herokuapp.com/login",
    "httpbin order form": "https://httpbin.org/forms/post",
}


def audit(page):
    r = Axe().run(page).response["violations"]
    by_impact = {"critical": 0, "serious": 0, "moderate": 0, "minor": 0}
    for v in r:
        by_impact[v.get("impact") or "minor"] += len(v["nodes"])
    return {"rules_failed": len(r), "elements_by_impact": by_impact,
            "unlabeled_form_fields": sum(len(v["nodes"]) for v in r if v["id"] in ("label", "select-name")),
            "rules": [{"id": v["id"], "impact": v["impact"], "elements": len(v["nodes"])} for v in r]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results_audit.json")
    a = ap.parse_args()
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, url in PAGES.items():
            try:
                p = b.new_page()
                p.goto(url, timeout=45000)
                p.wait_for_timeout(2500)
                out[name] = {"url": url, **audit(p)}
                i = out[name]["elements_by_impact"]
                print(f"{name:<42} critical {i['critical']:>3}  serious {i['serious']:>3}  unlabeled fields {out[name]['unlabeled_form_fields']}")
            except Exception as ex:
                out[name] = {"url": url, "error": str(ex).splitlines()[0][:120]}
                print(f"{name:<42} ERROR {out[name]['error']}")
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
