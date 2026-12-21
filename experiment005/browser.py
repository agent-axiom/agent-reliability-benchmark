import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
    page = b.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(
        sys.argv[1]
        if len(sys.argv) > 1
        else Path("docs/lab/real-bugs/index.html").resolve().as_uri()
    )
    for width in (320, 390, 810, 1360):
        page.set_viewport_size(dict(width=width, height=850))
        page.reload()
        assert page.locator("#board button").count() == 13, errors
        assert page.locator("#heat button").count() == 24
        assert not page.locator("#answer").inner_text()
        page.locator("#choices button").first.click()
        assert "Upstream PR" in page.locator("#answer").inner_text()
        page.locator("#next").click()
        assert not page.locator("#answer").inner_text()
        page.select_option("#case", "0")
        assert "1 of 24" in page.locator("#counter").inner_text()
        page.locator("#board button").first.click()
        assert "96 hits" in page.locator("#who").inner_text()
        page.locator("#heat button").last.click()
        assert "B24" in page.locator("#orders").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        print(width, "OK")
    assert not errors, errors
