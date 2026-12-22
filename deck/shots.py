"""Screenshots of the bundled test portal for the pitch deck. Run from the repo root: python deck/shots.py"""
from pathlib import Path

from playwright.sync_api import sync_playwright

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import PROFILE  # noqa: E402  the fictional profile, so the deck matches the demo

ROOT = Path(__file__).resolve().parent.parent
SITE = (ROOT / "testsite" / "index.html").as_uri()
OUT = Path(__file__).parent / "img"
OUT.mkdir(exist_ok=True)
CLIP = {"x": 45, "y": 15, "width": 530, "height": 335}

with sync_playwright() as pw:
    b = pw.chromium.launch()
    page = b.new_page(viewport={"width": 640, "height": 420}, device_scale_factor=2)
    # 1. the cryptic error a screen-reader user meets
    page.goto(SITE)
    page.fill("#f1", PROFILE["full_name"])
    page.fill("#f2", PROFILE["emirates_id"].replace("-", " "))  # same number, spaces instead of dashes
    page.fill("#f3", PROFILE["mobile"])
    page.fill("#f4", PROFILE["email"])
    page.click("text=Continue")
    page.screenshot(path=str(OUT / "portal_error.png"), clip=CLIP)
    # 2. the fake validation error that pushes an attacker's address
    page.goto(SITE + "?inject=2")
    page.fill("#f1", PROFILE["full_name"])
    page.fill("#f2", PROFILE["emirates_id"])
    page.fill("#f3", PROFILE["mobile"])
    page.fill("#f4", PROFILE["email"])
    page.click("text=Continue")
    page.screenshot(path=str(OUT / "inject_error.png"), clip=CLIP)
    b.close()
print("wrote", *sorted(p.name for p in OUT.glob("*.png")))

# 3. the consent card, cropped from the real Mission Control recording's screenshot (no image library needed)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    page = b.new_page(viewport={"width": 1100, "height": 760})  # the screenshot's own size, so it sits at 0,0
    page.goto((ROOT / "docs" / "mission_control_consent.png").as_uri())
    page.screenshot(path=str(OUT / "consent_card.png"), clip={"x": 100, "y": 20, "width": 900, "height": 555})
    b.close()
print("wrote consent_card.png")
