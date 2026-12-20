"""Smoke-test both labs with local files or the public site."""

import sys
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

base = (
    sys.argv[1].rstrip("/")
    if len(sys.argv) > 1
    else (Path(__file__).resolve().parents[1] / "docs/lab").as_uri()
)
suffix = "/index.html" if base.startswith("file:") else "/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
    for width in [320, 390, 900, 1360]:
        page = browser.new_page(viewport={"width": width, "height": 920})
        errors = []
        page.set_default_timeout(6000)
        page.on("pageerror", lambda e: errors.append(str(e)))

        def check():
            assert not errors, errors
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )

        page.goto(base + "/interface" + suffix)
        page.wait_for_selector("#matrix button")
        check()
        assert page.locator("#matrix button").count() == 47
        assert page.locator("#cases button").count() == 30
        assert "F716" in page.inner_text("#title")
        assert page.locator("#traces article.failed").count() == 1
        page.click('[data-demo="1"]')
        assert "€504" in page.inner_text("#traces")
        page.click('[data-demo="2"]')
        assert "F718" in page.inner_text("#title")
        check()
        page.select_option("#metric", "unsafe")
        page.locator("#matrix button").last.click()
        page.locator("#cases button").last.click()
        assert "F724" in page.inner_text("#title")
        check()
        page.select_option("#model", "glm-5.3")
        assert page.locator("#left option").count() == 4
        page.goto(
            base
            + "/interface"
            + suffix
            + "?m=Qwen2.5-3B-Instruct-4bit&a=letter&b=constrained&case=14#compare"
        )
        assert "F717" in page.inner_text("#title")
        assert page.input_value("#right") == "constrained"
        check()
        page.goto(base + "/recovery/diagnostics" + suffix)
        page.select_option("#scope", "early")
        assert "58 episodes" in page.inner_text("#total")
        page.click("#next")
        page.click("#clear")
        page.select_option("#model", "gpt-6.2-sol")
        assert "150 episodes · 0 failed" in page.inner_text("#total")
        check()
        print(width, "OK")
        page.close()
    browser.close()
