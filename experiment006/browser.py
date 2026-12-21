"""Interactive regression smoke test on local or deployed assets."""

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
        else Path("docs/lab/missing-test/index.html").resolve().as_uri()
    )
    for width in (320, 390, 810, 1360):
        page.set_viewport_size(dict(width=width, height=850))
        page.reload()
        assert page.locator("#board button").count() == 10, errors
        assert page.locator("#strip button").count() == 24
        page.select_option("#model", "gpt-6-luna")
        page.locator("#strip button").nth(2).click()
        assert page.locator("#attempts span").count() == 5
        assert "test_regression" in page.locator("#code").inner_text()
        assert "Verified" in page.locator("#verdict").inner_text()
        assert page.locator("#pr").get_attribute("href").endswith("/6856")
        page.locator("#board button").last.click()
        page.locator("#strip button").last.click()
        assert "B24" in page.locator("#verdict").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        print(width, "OK")
    assert not errors, errors
