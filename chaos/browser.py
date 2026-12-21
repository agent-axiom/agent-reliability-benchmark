"""Run against local files or the production site. Intercept all form and event requests."""

import sys
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

url = (
    sys.argv[1]
    if len(sys.argv) > 1
    else (Path(__file__).resolve().parents[1] / "docs/lab/chaos/index.html").as_uri()
)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    for width in [320, 390, 810, 1360]:
        page = browser.new_page(viewport={"width": width, "height": 900})
        errors = []
        sent = []

        def intercept(route):
            if route.request.url.endswith("request"):
                sent.append(route.request.post_data_json)
            route.fulfill(status=204)

        page.route("**/api/*", intercept)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6000)
        page.goto(url)
        page.wait_for_selector("#matrix button")
        assert page.locator("#matrix button").count() == n
        assert page.locator("#case option").count() == 20
        assert page.locator("#paths article").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        page.click('[data-try="F"]')
        assert "Duplicate" in page.inner_text("#demo")
        page.click('[data-view="outcomes"]')
        assert "Failed review" in page.inner_text("#matrix")
        assert "undefined" not in page.inner_text("#matrix")
        assert page.locator("#matrix tbody tr").first.locator("td").count() == 7
        page.click('[data-view="exposure"]')
        assert "Passed after write fault" in page.inner_text("#matrix")
        assert "undefined" not in page.inner_text("#matrix")
        assert page.locator("#explanation").is_visible()
        page.click('[data-view="risk"]')
        page.select_option("#tier", "pro")
        page.select_option("#domain", "inventory")
        assert "16/16" in page.inner_text("#baseline")
        page.select_option("#sort", "duplicate")
        page.locator("#matrix button").last.click()
        assert "INV-" in page.inner_text("#title")
        page.select_option("#case", "pay-02")
        page.select_option("#model", "gpt-6.2-sol")
        assert "503 unavailable" in page.inner_text("#paths")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        if url.startswith("https:"):
            page.fill("[name=email]", "test@example.org")
            page.check("[name=consent]")
            page.click("button[type=submit]")
            page.get_by_text("Request received.", exact=False).wait_for()
            assert len(sent) == 1 and sent[0]["campaign"] == "chaos"
        assert not errors, errors
        print(width, "OK", flush=True)
        page.close()
    browser.close()
