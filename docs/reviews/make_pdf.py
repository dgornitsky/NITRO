#!/usr/bin/env python3
"""Print the generated HTML review to PDF.

    pip install playwright && python3 docs/reviews/make_pdf.py

Uses the page's print stylesheet: the filter toolbar is hidden and
findings, cards and sections avoid breaking across pages.
"""
import pathlib
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
SLUG = "copilot-studio-yaml-review-2026-08-11"
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"


def main():
    src = (HERE / f"{SLUG}.html").as_uri()
    with sync_playwright() as p:
        kw = {}
        if pathlib.Path(CHROME).exists():
            kw["executable_path"] = CHROME
        b = p.chromium.launch(**kw)
        pg = b.new_page()
        pg.emulate_media(media="print", color_scheme="light")
        pg.goto(src)
        pg.wait_for_timeout(600)
        pg.pdf(path=str(HERE / f"{SLUG}.pdf"), format="A4",
               margin={"top": "14mm", "bottom": "16mm", "left": "12mm", "right": "12mm"},
               print_background=True, display_header_footer=True,
               header_template='<div></div>',
               footer_template=(
                   '<div style="width:100%;font:9px -apple-system,sans-serif;color:#9b9ba3;'
                   'padding:0 12mm;display:flex;justify-content:space-between">'
                   '<span>NITRO · Copilot Studio configuration review · 2026-08-11</span>'
                   '<span class="pageNumber"></span></div>'))
        b.close()
    print(f"  {SLUG}.pdf")


if __name__ == "__main__":
    main()
