"""Check the interactive lab against the published scores on four viewports."""

import json
import os
import sys
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright


data = Path(__file__).resolve().parents[1] / "docs/lab/information/experiment015.jsonl"
rows = list(map(json.loads, data.read_text().splitlines()))
standard = [r for r in rows if r["arm"] == "standard"]
ratio = sum(r["loss"] for r in standard) / sum(r["correct"] for r in standard)


def check_ratio(locator, expected):
    actual = locator.inner_text()
    if expected is None:
        assert actual == "—", actual
    else:
        assert abs(float(actual) - expected) <= 0.005001, (actual, expected)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console", lambda msg: errors.append(msg.text) if msg.type == "error" else None
    )
    for width in (320, 390, 810, 1360):
        page.set_viewport_size(dict(width=width, height=850))
        page.goto(sys.argv[1])
        page.wait_for_selector("#models button")
        assert page.locator("#models tr").count() == 10
        assert page.locator("#menus button").count() == 5
        assert page.locator("#policies .row").count() == 7
        assert page.locator("#trial option").count() == 640
        check_ratio(page.locator("#number"), ratio)
        page.select_option("#model", "hosted")
        assert page.locator("#trial option").count() == 256
        page.select_option("#model", "mlx")
        assert page.locator("#trial option").count() == 384
        model = "gpt-6.2-sol"
        page.select_option("#model", model)
        assert page.locator("#trial option").count() == 64
        page.select_option("#trial", index=63)
        assert "T16" in page.locator("#symptom").inner_text()
        assert page.locator("#choices li").count() == 4
        assert page.locator("#trace article").count() == 2
        for i, arm in enumerate(
            (
                "standard",
                "low_risk",
                "discount_scan",
                "discount_review",
                "discount_defer",
            )
        ):
            menu = page.locator("#menus button").nth(i)
            menu.click()
            assert menu.get_attribute("aria-pressed") == "true"
            assert "T16" in page.locator("#symptom").inner_text()
            group = [r for r in rows if r["model"] == model and r["arm"] == arm]
            assert len(group) == 64
            hits = sum(r["correct"] for r in group)
            expected = sum(r["loss"] for r in group) / hits if hits else None
            check_ratio(menu.locator("strong"), expected)
            check_ratio(page.locator("#policies .ratio b").first, expected)
            check_ratio(page.locator("#policies .ratio b").last, None)
            observed = page.locator("#policies").inner_text()
            pair = page.locator("#trace").inner_text()
            page.locator("#penalty").press("End")
            assert "Offline replay" in page.locator("#mode").inner_text()
            updated = sum(r["fee"] + 100 * r["wrong"] for r in group)
            check_ratio(
                page.locator("#policies .ratio b").first,
                updated / hits if hits else None,
            )
            assert page.locator("#trace").inner_text() == pair
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
            page.locator("#reset").click()
            assert page.locator("#policies").inner_text() == observed
        page.select_option("#alternative", "discount_review")
        page.select_option("#filter", "switch")
        count = page.locator("#trial option").count()
        assert page.locator("#empty").is_visible() == (count == 0)
        page.select_option("#filter", "same")
        assert page.locator("#trial option").count() + count == 64
        page.select_option("#filter", "all")
        page.locator("#models button").last.click()
        assert (
            page.locator("#model").input_value()
            == page.locator("#models button").last.inner_text()
        )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        print(width, "OK")
    page.select_option("#trial", index=29)
    key = page.locator("#trial").input_value()
    trace = page.locator("#trace").inner_text()
    href = page.locator("#permalink").get_attribute("href")
    page.locator("#permalink").click()
    page.wait_for_url(urljoin(sys.argv[1], href))
    page.wait_for_selector("#trace article")
    assert page.locator("#trial").input_value() == key
    assert page.locator("#trace").inner_text() == trace
    page.locator("a", has_text="See both decisions").click()
    page.wait_for_url("**/?pair=gpt-6.2-sol/T11/0&menu=discount_scan#detail")
    page.wait_for_selector("#trace article")
    assert page.locator("#trial").input_value() == "gpt-6.2-sol/T11/0"
    assert "40" in page.locator("#trace article").first.inner_text()
    assert "Correct" in page.locator("#trace article").last.inner_text()
    page.select_option("#model", "Qwen3-1.7B-4bit")
    assert "A 320" in page.locator("#stability").text_content()
    assert not errors, errors
    browser.close()
