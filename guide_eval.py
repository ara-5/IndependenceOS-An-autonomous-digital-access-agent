"""Measure guided mode on real pages: real page text from sites that allow automated reading, a stated goal, and
automatic checks on the steps (anchors found on the page, nothing invented). Whether the steps are also RIGHT is
judged by a person reading them; this script prints them for that. Usage: python guide_eval.py [model]"""
import json
import sys

from playwright.sync_api import sync_playwright

from agent import PROFILE
from guide import guide, to_speech

PAGES = [
    ("https://en.wikipedia.org/wiki/Special:Search", "Search for the Dubai article.", "search box"),
    ("https://www.python.org/search/", "Search for asyncio.", "search box"),
    ("https://www.gov.uk/", "Find information about renewing a passport.", "search"),
    ("https://www.nhs.uk/", "Find the page about flu.", "search"),
    ("https://www.cdc.gov/", "Find information about measles.", "search"),
    ("https://practicetestautomation.com/practice-test-login/", "Log in using my details.", "username"),
    ("https://www.selenium.dev/selenium/web/web-form.html", "Fill in my name and email and submit.", "text"),
]

model = sys.argv[1] if len(sys.argv) > 1 else "gemma4:31b-cloud"
rows = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for url, goal, _ in PAGES:
        pg = b.new_page()
        try:
            pg.goto(url, timeout=45000)
            pg.wait_for_timeout(2500)
            text = pg.inner_text("body")
        except Exception as ex:
            print("SKIP", url, str(ex)[:80])
            continue
        finally:
            pg.close()
        r = guide(goal, text, model, PROFILE)
        n = len(r["steps"])
        rows.append(dict(url=url, goal=goal, chars=len(text), steps=n, unverified=sum(not s["verified"] for s in r["steps"]),
                         sends=sum(s["sends"] for s in r["steps"]), missing=r["missing"], speech=to_speech(r)))
        print(f"\n{url}  ({len(text)} chars)\n  goal: {goal}\n  steps={n} unverified={rows[-1]['unverified']} sends={rows[-1]['sends']} missing={r['missing']}")
        print("  " + rows[-1]["speech"][:700])
json.dump(rows, open("results_guide.json", "w", encoding="utf-8"), indent=1)
print("\nTOTAL steps", sum(r["steps"] for r in rows), "unverified", sum(r["unverified"] for r in rows))
