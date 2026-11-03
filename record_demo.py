"""Record the real Mission Control page while the real agent does the renewal.

A script plays the user (types the rent, presses Y to approve), so this is a recording of the
system working, not of a person using it. Writes to docs/: a .webm video and screenshots.
Usage: python record_demo.py [--model gemma4:31b-cloud]
"""
import argparse
import shutil
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

from agent import PROFILE, run_task
from app import Session, make_server

DOCS = Path(__file__).parent / "docs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:31b-cloud")
    a = ap.parse_args()
    DOCS.mkdir(exist_ok=True)

    def run(s):
        m = run_task(a.model, s.approve, s.answer, log=lambda *_: None, on_event=s.on_event)
        ok = m["success"] and m["correct"]
        return {"ok": ok, "text": "Done. Your renewal was submitted." if ok
                else "I could not finish. Nothing was submitted without your approval."}

    server = make_server(Session(run), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    tmp = DOCS / "_video"
    shot_consent = False
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1100, "height": 760}, record_video_dir=str(tmp),
                                  record_video_size={"width": 1100, "height": 760})
        page = ctx.new_page()
        page.goto(f"http://127.0.0.1:{port}/")
        page.uncheck("#speak")
        page.wait_for_timeout(1200)
        page.click("#start")
        for _ in range(40):  # answer whatever the agent asks, until it finishes
            page.wait_for_function(
                "document.querySelector('[role=alertdialog],[role=dialog]') || "
                "['Done','Stopped'].includes(document.getElementById('status').textContent)", timeout=180000)
            if page.query_selector("[role=alertdialog]"):
                question = page.inner_text("#cq")
                page.wait_for_timeout(1800)  # let a viewer read it
                if "This will send" in question and not shot_consent:
                    page.screenshot(path=str(DOCS / "mission_control_consent.png"))
                    shot_consent = True
                page.keyboard.press("y")
            elif page.query_selector("[role=dialog]"):
                q = page.inner_text("#aq").lower()
                page.wait_for_timeout(1200)
                page.fill("#ans", PROFILE["email"] if "email" in q else "The annual rent is AED 85,000.")
                page.click("button[type=submit]")
            else:
                break
            page.wait_for_timeout(500)
        page.wait_for_timeout(2500)
        status = page.inner_text("#status")
        page.screenshot(path=str(DOCS / "mission_control_done.png"))
        video = page.video.path()
        ctx.close()
        browser.close()
    server.shutdown()
    shutil.move(video, DOCS / "mission_control_demo.webm")
    shutil.rmtree(tmp, ignore_errors=True)
    print("final status:", status)


if __name__ == "__main__":
    main()
