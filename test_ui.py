"""End-to-end check of the Mission Control page in a real browser."""
import threading

from playwright.sync_api import sync_playwright

from app import Session, make_server


def test_keyboard_no_stops_and_the_page_announces_it():
    results = []

    def run(s):
        ok = s.approve("This will send: Annual rent: 85000. Click Confirm and submit?")
        results.append(ok)
        return {"ok": ok, "text": "Done." if ok else "I stopped because you said no. Nothing was submitted."}

    server = make_server(Session(run), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            p = b.new_page()
            p.goto(f"http://127.0.0.1:{port}/")
            p.uncheck("#speak")
            p.click("#start")
            p.wait_for_selector("[role=alertdialog]")
            assert "Annual rent: 85000" in p.inner_text("#cq")
            assert p.evaluate("document.activeElement.id") == "n"   # focus starts on the safe choice
            p.keyboard.press("n")
            p.wait_for_function("document.getElementById('status').textContent === 'Stopped'")
            assert "Nothing was submitted" in p.inner_text("#sub")
            assert p.query_selector("[role=alertdialog]") is None
            p.screenshot(path=str(__import__("pathlib").Path(__file__).parent / "docs_screenshot_stopped.png"))
            b.close()
        assert results == [False]
    finally:
        server.shutdown()
