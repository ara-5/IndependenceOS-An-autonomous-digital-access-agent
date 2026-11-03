"""Mission Control must pass its own accessibility audit (axe-core) in its main states."""
import threading

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

from app import Session, make_server


def serious(page):
    return [(v["id"], v["impact"], len(v["nodes"])) for v in Axe().run(page).response["violations"]
            if v["impact"] in ("critical", "serious")]


def test_no_critical_or_serious_violations_idle_consent_and_question():
    def run(s):
        s.approve("This will send: Annual rent: 85000. Click Confirm and submit?")
        s.answer("What is the annual rent?")
        return {"ok": True, "text": "Done."}

    server = make_server(Session(run), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            p = b.new_page()
            p.goto(f"http://127.0.0.1:{port}/")
            p.uncheck("#speak")
            assert serious(p) == [], "idle"
            p.click("#start")
            p.wait_for_selector("[role=alertdialog]")
            assert serious(p) == [], "consent card"
            p.keyboard.press("y")
            p.wait_for_selector("[role=dialog]")
            assert serious(p) == [], "question card"
            b.close()
    finally:
        server.shutdown()
