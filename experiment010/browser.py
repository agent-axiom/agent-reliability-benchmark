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
        assert page.locator("#board .row").count() == 5
        assert page.locator("#strip button").count() == 16
        page.select_option("#model", "gpt-6-luna")
        for i, policy in enumerate(
            ["absent", "accurate", "stale", "partial", "conflict"]
        ):
            page.select_option("#state", policy)
            page.select_option("#rotation", str(i % 4))
            page.locator("#strip button").last.click()
            assert "T16" in page.locator("#symptom").inner_text()
            assert "Independent calls" in page.locator("#cards").inner_text()
            assert page.locator("#choices li").count() == 4
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        print(width, "OK")
    assert not errors, errors
