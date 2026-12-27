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
        assert page.locator("#board .row").count() == 5
        assert "640 episodes" in page.locator("#scope").inner_text()
        page.select_option("#model", "hosted")
        assert "256 episodes" in page.locator("#scope").inner_text()
        page.select_option("#model", "gpt-6.2-sol")
        page.select_option("#filter", "loss")
        assert page.locator("#empty").is_visible()
        page.select_option("#filter", "any")
        assert page.locator("#trial option").count() == 64
        page.select_option("#trial", "63")
        assert "T16" in page.locator("#symptom").inner_text()
        assert page.locator("#actions .action").count() == 5
        assert page.locator("#choices li").count() == 4
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        page.select_option("#cohort", "observed")
        assert page.locator("#models tr").count() == 6
        assert "604 episodes" in page.locator("#scope").inner_text()
        for arm in ["absent", "accurate", "partial", "conflict", "stale"]:
            page.select_option("#arm", arm)
            page.select_option("#filter", "any")
            assert "Observed in 011" in page.locator("#trace").inner_text()
            assert page.locator("#choices li[data-mark=pass]").count() == 2
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
        page.locator("#models button").last.click()
        assert (
            page.locator("#model").input_value()
            == page.locator("#models button").last.inner_text()
        )
        page.select_option("#apply", "stop")
        assert "2173 / 3200" in page.locator("#combined").inner_text()
        page.select_option("#apply", "evidence")
        assert "2173 / 3200" not in page.locator("#combined").inner_text()
        print(width, "OK")
    assert not errors, errors
