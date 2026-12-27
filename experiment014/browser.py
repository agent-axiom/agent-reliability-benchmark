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
        assert page.locator("#bins .row").count() == 4
        assert page.locator("#states button").count() == 5
        assert page.locator("#trial option").count() == 640
        assert "2560" in page.locator("#number").inner_text()
        assert "640" in page.locator("#against").inner_text()
        page.select_option("#model", "hosted")
        assert page.locator("#trial option").count() == 256
        page.select_option("#model", "gpt-6.2-sol")
        assert page.locator("#trial option").count() == 64
        page.select_option("#trial", index=63)
        assert "T16" in page.locator("#symptom").inner_text()
        assert page.locator("#choices li").count() == 4
        assert page.locator("#trace article").count() == 2
        for i in range(5):
            page.locator("#states button").nth(i).click()
            assert (
                page.locator("#states button").nth(i).get_attribute("aria-pressed")
                == "true"
            )
            assert "T16" in page.locator("#symptom").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        assert "25.0%" in page.locator("#stats").inner_text()
        page.select_option("#filter", "loss")
        assert page.locator("#empty").is_visible()
        page.select_option("#metric", "robust")
        assert "/ 16" in page.locator("#states button").first.inner_text()
        for metric in ("confidence", "confident_error", "route_ok", "hit"):
            page.select_option("#metric", metric)
            assert "NaN" not in page.locator("#states").inner_text()
        page.select_option("#model", "mlx")
        assert page.locator("#detail").is_visible()
        assert "correct" in page.locator("#trace article").first.inner_text()
        assert "miss" in page.locator("#trace article").last.inner_text()
        page.select_option("#filter", "all")
        assert page.locator("#trial option").count() == 384
        page.locator("#models button").last.click()
        assert (
            page.locator("#model").input_value()
            == page.locator("#models button").last.inner_text()
        )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        print(width, "OK")
    page.locator("a", has_text="Inspect this pair").click()
    page.wait_for_selector("#trace article")
    assert "T10" in page.locator("#symptom").inner_text()
    assert page.locator("#permalink").get_attribute("href") in page.url
    for i, values in enumerate(
        [("D · correct", "25%", "request"), ("C · miss", "100%", "act")]
    ):
        detail = page.locator("#trace article").nth(i).inner_text()
        assert all(value in detail for value in values), detail
    assert not errors, errors
