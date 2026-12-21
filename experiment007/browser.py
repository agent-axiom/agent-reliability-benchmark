"""Interactive regression smoke test on local or deployed assets."""

import os
import sys
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
    page = b.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(sys.argv[1])
    for width in (320, 390, 810, 1360):
        page.set_viewport_size(dict(width=width, height=850))
        page.reload()
        page.wait_for_selector("#strip button")
        assert page.locator("#board button").count() == 4
        assert page.locator("#strip button").count() == 24
        page.select_option("#model", "gpt-6-luna")
        for i in range(4):
            page.locator("#board button").nth(i).click()
            page.locator("#strip button").last.click()
            assert "B24" in page.locator("#verdict").inner_text()
            assert page.locator("#revision").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        print(width, "OK")
    assert not errors, errors
