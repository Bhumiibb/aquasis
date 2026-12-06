"""M8: screenshot the running app for design QA.

Usage: .venv/Scripts/python tools/shoot.py [suffix]
Saves outputs/qa_top<suffix>.png (first screen at 1440x900) and outputs/qa_full<suffix>.png
(full page). Start Streamlit first; this only reads http://localhost:8501.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = "http://localhost:8501"


def main(suffix=""):
    out = ROOT / "outputs"
    with sync_playwright() as p:
        # Installed Microsoft Edge: no 150 MB Chromium download (the disk is nearly full)
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(URL, wait_until="networkidle")
        page.wait_for_selector(".aq-headline", timeout=60_000)
        # The map lives in an iframe; wait for its tiles and the stretch lines
        frame = page.frame_locator('iframe[title="streamlit_folium.st_folium"]')
        frame.locator(".leaflet-tile-loaded").first.wait_for(timeout=60_000)
        frame.locator("path.leaflet-interactive").first.wait_for(timeout=60_000)
        page.wait_for_timeout(2500)  # fonts, ribbon iframe and chart settle
        page.screenshot(path=str(out / f"qa_top{suffix}.png"))
        # Streamlit scrolls inside its own container, so size the viewport to the content
        height = page.evaluate(
            "() => { const m = document.querySelector('[data-testid=\"stMain\"]');"
            " return Math.max(m ? m.scrollHeight : 0, document.body.scrollHeight); }")
        page.set_viewport_size({"width": 1440, "height": int(height) + 40})
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / f"qa_full{suffix}.png"), full_page=True)
        browser.close()
    print(f"Saved outputs/qa_top{suffix}.png and outputs/qa_full{suffix}.png")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
