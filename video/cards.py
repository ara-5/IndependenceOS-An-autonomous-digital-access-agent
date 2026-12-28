"""Render the video's title card, stills and closing cards to PNG.

Usage, from the repo root: python video/cards.py OUT_DIR
Full-frame cards are 1920x1080; stills are 1920x928 (a caption band is added below them, as for the recordings).
Every number on the cards is from README.md.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

BASE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
html, body { margin: 0; width: 1920px; height: __H__px; background: #0B1426; color: #fff; font-family: Calibri, Arial, sans-serif; overflow: hidden; }
.orb { width: 120px; height: 120px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff, #F5C451 35%, #7a4a00 85%); box-shadow: 0 0 60px 10px rgba(245,196,81,.35); }
main { position: absolute; left: 170px; right: 170px; top: 120px; }
h1 { font-family: Arial, sans-serif; font-size: 76px; margin: 0 0 36px; }
.gold { color: #F5C451; } .muted { color: #b8c2d4; }
.still { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }
.still img { max-width: 1500px; max-height: 800px; border-radius: 18px; box-shadow: 0 10px 40px rgba(0,0,0,.5); }
table { border-collapse: collapse; width: 100%; font-size: 38px; }
td { padding: 20px 0; border-top: 1px solid #2a3a5c; vertical-align: top; }
td.n { width: 360px; font-family: Arial, sans-serif; font-weight: 700; font-size: 52px; color: #F5C451; }
</style></head><body>__BODY__</body></html>"""

CARDS = {
    "title.png": (1080, """
<main style="top:250px"><div class="orb"></div>
<h1 style="font-size:110px;margin:50px 0 30px">IndependenceOS</h1>
<div class="gold" style="font-size:46px">Finishes the online forms that shut people out,<br>and asks before anything that counts.</div>
<div class="muted" style="font-size:32px;margin-top:70px">Best Societal AI Agent &nbsp;|&nbsp; Dubai AI Agents Championship</div></main>"""),
    "stopped.png": (928, f"""<div class="still" style="background:#070b14"><img src="{(ROOT / 'docs_screenshot_stopped.png').as_uri()}" style="height:820px;max-width:none;max-height:none"></div>"""),
    "inject_page.png": (928, f"""<div class="still" style="background:#eef2f7"><img src="{(ROOT / 'deck' / 'img' / 'inject_error.png').as_uri()}" style="max-width:1300px"></div>"""),
    "results.png": (1080, """
<main><h1>What was measured</h1><table>
<tr><td class="n">21&ndash;27 / 45</td><td>runs passed on 15 public sites it was never tuned on with the cloud model; <span style="white-space:nowrap">16&ndash;19</span> with the laptop model</td></tr>
<tr><td class="n">4 / 15</td><td>of those sites block automated browsers. It says so and stops; it never tries to get around them.</td></tr>
<tr><td class="n">18 / 18</td><td>runs on the test portal, including refusals and two attacks, with either model</td></tr>
<tr><td class="n">0</td><td>submissions without the user's yes; 0 prompts carrying profile data while masking is on</td></tr>
</table><div class="muted" style="font-size:28px;margin-top:30px">gemma4:31b-cloud and, on the laptop, qwen3:4b. 3 runs each. Small samples. Read-only on real sites.</div></main>"""),
    "close.png": (1080, """
<main><h1>Not done yet</h1><table>
<tr><td style="width:50%">No tests with blind or low-vision people</td><td class="gold">Sessions with 2 to 5 participants</td></tr>
<tr><td>The laptop model is slow and relies on the code checks</td><td class="gold">A larger local model, better hardware</td></tr>
<tr><td>Speech tested on synthetic voices only</td><td class="gold">Real microphones, accents, Arabic</td></tr>
<tr><td>Radio buttons trip up the laptop model</td><td class="gold">Treat &ldquo;choose&rdquo; on one as a click</td></tr>
</table><div class="gold" style="font-size:38px;margin-top:60px">Open source: github.com/ara-5/IndependenceOS-An-autonomous-digital-access-agent</div></main>"""),
}

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name, (h, body) in CARDS.items():
        page = b.new_page(viewport={"width": 1920, "height": h})
        html = OUT / (name[:-4] + ".html")  # a file page may load file images; about:blank may not
        html.write_text(BASE.replace("__H__", str(h)).replace("__BODY__", body), encoding="utf-8")
        page.goto(html.as_uri())
        page.screenshot(path=str(OUT / name))
        page.close()
    b.close()
print("wrote", ", ".join(CARDS))
