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
        page.wait_for_selector("#models button")
        assert page.locator("#models tr").count() == 10
        assert page.locator("#board .row").count() == 4
        assert page.locator("#states button").count() == 5
        assert page.locator("#trial option").count() == 640
        page.select_option("#model", "hosted")
        assert page.locator("#trial option").count() == 256
        page.select_option("#model", "gpt-6.2-sol")
        assert page.locator("#trial option").count() == 64
        page.select_option("#trial", index=63)
        assert "T16" in page.locator("#symptom").inner_text()
        assert page.locator("#choices li").count() == 4
        assert page.locator("#actions .action").count() == 4
        for i in range(5):
            page.locator("#states button").nth(i).click()
            assert (
                page.locator("#rules button").nth(i).get_attribute("aria-pressed")
                == "true"
            )
            assert "T16" in page.locator("#symptom").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        page.select_option("#filter", "pass")
        assert page.locator("#empty").is_visible()
        page.select_option("#metric", "robust")
        assert "/ 16" in page.locator("#states button").first.inner_text()
        page.select_option("#metric", "review")
        page.select_option("#model", "mlx")
        page.select_option("#filter", "pass")
        assert page.locator("#detail").is_visible()
        page.locator("#rules button").first.click()
        assert "Correct" in page.locator("#trace").inner_text()
        page.locator("#models button").last.click()
        assert (
            page.locator("#model").input_value()
            == page.locator("#models button").last.inner_text()
        )
        print(width, "OK")
    assert not errors, errors
