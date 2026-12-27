"""Compare the rendered lab with the frozen price decisions on four viewports."""

import json
import os
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "docs/lab/budget/experiment016.jsonl"
ROWS = list(map(json.loads, SOURCE.read_text().splitlines()))
PREFIXES = ("", "independent_", "paced_", "probe_", "submit_", "oracle_")


def fit(page, width):
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width


def check_policy_table(page, model, budget):
    rows = [r for r in ROWS if r["model"] == model and r["budget"] == budget]
    assert len(rows) == 128
    for i, prefix in enumerate(PREFIXES):
        row = page.locator("#policies .row").nth(i)
        expected = sum(r[prefix + "loss"] for r in rows) / 8
        assert abs(float(row.locator(".mean b").inner_text()) - expected) < 0.00501
        assert (
            row.locator(".counts b").inner_text()
            == f"{sum(r[prefix + 'correct'] for r in rows)} correct"
        )


def check_run(page, model, budget, order, rotation, step):
    run_id = f"{budget}-{order}-{rotation}"
    rows = sorted(
        [r for r in ROWS if r["model"] == model and r["run_id"] == run_id],
        key=lambda r: r["step"],
    )
    assert len(rows) == 16
    r = rows[step - 1]
    assert page.locator("#configuration").input_value() == model
    assert page.locator("#ticks [aria-pressed=true]").inner_text().strip() == str(step)
    assert page.locator("#case").inner_text().startswith(r["case_id"]), (
        page.locator("#rotation").input_value(),
        page.locator("#permalink").get_attribute("href"),
        page.locator("#case").inner_text(),
        r["case_id"],
    )
    assert page.locator("#stats b").last.inner_text() == str(
        sum(x["loss"] for x in rows)
    )
    assert (
        page.locator("#permalink").get_attribute("href")
        == f"?run={model}/{run_id}&step={step}#detail"
    )
    assert f"{r['before']} → {r['after']}" in page.locator("#cursor").inner_text()
    assert page.locator("#tests li").count() == 4
    assert page.locator("#trace article").count() == 2
    assert (
        "Automatic submission" in page.locator("#trace article").first.inner_text()
    ) == (r["blocked"] or r["invalid"])
    assert "NaN" not in page.locator("#agentLine").get_attribute("d")
    assert "NaN" not in page.locator("#pacedLine").get_attribute("d")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    url = sys.argv[1]
    model = "gpt-6.2-sol"
    for width in (320, 390, 810, 1360):
        page.set_viewport_size(dict(width=width, height=850))
        page.goto(url)
        page.wait_for_selector("#models button", timeout=60000)
        assert page.locator("#models tr").count() == 10
        assert page.locator("#balances button").count() == 4
        assert page.locator("#policies .row").count() == len(PREFIXES)
        assert page.locator("#configuration option").count() == 10
        assert page.locator("#ticks button").count() == 16
        fit(page, width)
        for group, n in (("hosted", 4), ("mlx", 6), (model, 1)):
            page.select_option("#model", group)
            assert page.locator("#configuration option").count() == n
        for index, budget in enumerate((8, 16, 32, 64)):
            page.locator("#balances button").nth(index).click()
            assert page.locator("#budget").input_value() == str(budget)
            assert page.locator("#tableBudget").input_value() == str(budget)
            check_policy_table(page, model, budget)
            fit(page, width)
        page.select_option("#rotation", index=3)
        page.locator("#ticks button").last.click()
        check_run(page, model, 64, "forward", 3, 16)
        assert page.locator("#next").is_disabled()
        case = page.locator("#case").inner_text()
        page.locator("#opposite").click()
        check_run(page, model, 64, "reverse", 3, 1)
        assert page.locator("#case").inner_text() == case
        assert page.locator("#prev").is_disabled()
        page.locator("#next").click()
        page.select_option("#budget", "8")
        check_run(page, model, 8, "reverse", 3, 2)
        page.select_option("#tableBudget", "16")
        assert page.locator("#budget").input_value() == "16"
        page.locator("#models button").last.click()
        assert (
            page.locator("#model").input_value()
            == page.locator("#models button").last.inner_text()
        )
        fit(page, width)
        print(width, "OK")
    page.locator("#ticks button").nth(9).click()
    url2 = urljoin(url, page.locator("#permalink").get_attribute("href"))
    record = page.locator("#trace").inner_text()
    page.locator("#permalink").click()
    page.wait_for_url(url2)
    page.wait_for_selector("#trace article")
    assert page.locator("#trace").inner_text() == record
    check_run(page, page.locator("#model").input_value(), 16, "reverse", 3, 10)
    page.locator("a", has_text="Inspect both decisions").click()
    page.wait_for_url("**/?run=glm-5.3/64-reverse-2&step=8#detail")
    page.wait_for_selector("#trace article")
    check_run(page, "glm-5.3", 64, "reverse", 2, 8)
    assert "T11" in page.locator("#case").inner_text()
    assert "Wrong" in page.locator("#trace article").first.inner_text()
    assert "Correct" in page.locator("#trace article").last.inner_text()
    assert not errors, errors
    browser.close()
