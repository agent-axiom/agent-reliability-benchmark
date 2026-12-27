"""Check the lab offline from docs/ or against a supplied deployment URL."""

import json
from decimal import Decimal
import os
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
SOURCE = DOCS / "lab/reserve/experiment017.jsonl"
PAIRS = dict(alert="surprise", surprise="alert", clear="quiet", quiet="clear")
PREFIXES = ("", "reserve_", "adaptive_", "probe_", "submit_", "oracle_")


def check_policy_table(page, data, model, arm):
    rows = [r for r in data if r["model"] == model and r["arm"] == arm]
    assert len(rows) == 128
    for i, prefix in enumerate(PREFIXES):
        row = page.locator("#policies .row").nth(i)
        expected = sum(r[prefix + "loss"] for r in rows) / 8
        assert abs(float(row.locator(".mean b").inner_text()) - expected) < 0.00501
        assert (
            row.locator(".counts b").inner_text()
            == f"{sum(r[prefix + 'correct'] for r in rows)} correct"
        )
    saved = sum(r["after"] for r in rows if r["step"] == 12) / 8
    assert (
        f"{saved:.2f} left after 12"
        in page.locator("#scenarios [aria-pressed=true]").inner_text()
    )


def check_pair(page, data, model, arm, order, rotation, step):
    assert page.locator("#configuration").input_value() == model
    assert page.locator("#scenario").input_value() == arm
    assert page.locator("#tableScenario").input_value() == arm
    assert page.locator("#ticks [aria-pressed=true]").inner_text().strip() == str(step)
    assert (
        page.locator("#permalink").get_attribute("href")
        == f"?run={model}/{arm}-{order}-{rotation}&step={step}#detail"
    )
    assert page.locator("#tests li").count() == 4
    for i, name in enumerate((arm, PAIRS[arm])):
        run_id = f"{name}-{order}-{rotation}"
        rows = sorted(
            [r for r in data if r["model"] == model and r["run_id"] == run_id],
            key=lambda r: r["step"],
        )
        assert len(rows) == 16
        r = rows[step - 1]
        assert page.locator("#case").inner_text().startswith(r["case_id"])
        assert (
            page.locator("#stakes")
            .inner_text()
            .startswith("Critical" if r["critical"] else "Routine")
        )
        assert page.locator("#ticks .critical").count() == sum(
            x["critical"] for x in rows
        )
        card = page.locator("#paired div").nth(i)
        assert card.locator("b").first.inner_text() == f"{rows[11]['after']} / 24 left"
        assert (
            card.locator("b").last.inner_text()
            == f"{sum(x['loss'] for x in rows)} loss"
        )
        assert f"{r['before']} → {r['after']}" in page.locator("#cursor").inner_text()
        trace = page.locator("#trace article").nth(i)
        assert trace.locator("strong").inner_text() == f"{r['loss']} loss units"
        assert ("Automatic submission" in trace.inner_text()) == (
            r["blocked"] or r["invalid"]
        )
        assert "NaN" not in page.locator(
            ("#agentLine", "#pairedLine")[i]
        ).get_attribute("d")
        assert ", ".join(str(x["after"]) for x in rows) in page.locator(
            "#chart"
        ).get_attribute("aria-label")


def check(url=None, source=SOURCE):
    data = list(map(json.loads, source.read_text().splitlines()))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/reserve/"
            files = {
                "/lab/reserve/": SOURCE.parent / "index.html",
                "/lab/reserve/view.js": SOURCE.parent / "view.js",
                "/lab/reserve/experiment017.jsonl": source,
                "/lab/transfer/experiment008-cases.jsonl": DOCS
                / "lab/transfer/experiment008-cases.jsonl",
                "/lab/lab.css": DOCS / "lab/lab.css",
                "/mark.svg": DOCS / "mark.svg",
            }
            page.route(
                "**/*",
                lambda route: route.fulfill(
                    path=files[urlsplit(route.request.url).path]
                ),
            )
        model = "gpt-6.2-sol"
        for width in (320, 390, 810, 1360):
            page.set_viewport_size(dict(width=width, height=850))
            page.goto(url)
            page.wait_for_selector("#models button", timeout=60000)
            assert page.locator("#models tr").count() == 10
            for n, arm in enumerate(("alert", "surprise")):
                full = sum(
                    r["arm"] == arm and r["step"] == 12 and r["after"] == 24
                    for r in data
                )
                assert page.locator("#figure b").nth(n).inner_text() == f"{full} / 80"
            balances = {
                (r["model"], r["rotation"], r["order"], r["arm"]): r["after"]
                for r in data
                if r["step"] == 12
            }
            mismatch = sum(
                v != balances[m, rot, order, "quiet"]
                for (m, rot, order, a), v in balances.items()
                if a == "surprise"
            )
            assert (
                page.locator("#noise")
                .inner_text()
                .startswith(f"In {mismatch} of 80 pairs")
            )
            assert page.locator("#scenarios button").count() == 4
            assert page.locator("#policies .row").count() == len(PREFIXES)
            assert page.locator("#configuration option").count() == 10
            assert page.locator("#ticks button").count() == 16
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
            for group, n in (("hosted", 4), ("mlx", 6), (model, 10)):
                page.select_option("#model", group)
                assert page.locator("#configuration option").count() == n
                if group in ("hosted", "mlx"):
                    for idx, arm in enumerate(PAIRS):
                        total = sum(
                            r["loss"]
                            for r in data
                            if r["arm"] == arm
                            and (r["backend"] == "mlx") == (group == "mlx")
                        )
                        assert (
                            page.locator("#scenarios button strong")
                            .nth(idx)
                            .inner_text()
                            == f"{Decimal(total) / (n * 8):.2f}"
                        )
            for index, arm in enumerate(PAIRS):
                page.locator("#scenarios button").nth(index).click()
                check_policy_table(page, data, model, arm)
                check_pair(page, data, model, arm, "forward", 0, 13)
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), width
            page.select_option("#configuration", "glm-5.3")
            assert page.locator("#model").input_value() == "glm-5.3"
            page.select_option("#configuration", model)
            page.select_option("#rotation", index=3)
            page.locator("#ticks button").last.click()
            check_pair(page, data, model, "quiet", "forward", 3, 16)
            assert page.locator("#next").is_disabled()
            case = page.locator("#case").inner_text()
            page.select_option("#order", "reverse")
            check_pair(page, data, model, "quiet", "reverse", 3, 1)
            assert page.locator("#case").inner_text() == case
            assert page.locator("#prev").is_disabled()
            page.locator("#next").click()
            page.select_option("#scenario", "alert")
            check_pair(page, data, model, "alert", "reverse", 3, 2)
            page.locator("#swap").click()
            check_pair(page, data, model, "surprise", "reverse", 3, 2)
            page.select_option("#tableScenario", "clear")
            page.locator("#models button").last.click()
            chosen = page.locator("#models button").last.inner_text()
            assert page.locator("#model").input_value() == chosen
            check_pair(page, data, chosen, "clear", "reverse", 3, 2)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
            print(width, "OK", flush=True)
        page.select_option("#model", "")
        page.select_option("#scenario", "alert")
        if page.locator("#examples button").count():
            page.locator("#examples button").first.click()
            key = page.locator("#configuration").input_value()
            step = int(page.locator("#ticks [aria-pressed=true]").inner_text())
            check_pair(
                page,
                data,
                key,
                "alert",
                page.locator("#order").input_value(),
                int(page.locator("#rotation").input_value()),
                step,
            )
        page.select_option("#model", chosen)
        page.select_option("#rotation", index=3)
        page.select_option("#order", "reverse")
        page.locator("#ticks .critical").first.click()
        step = int(page.locator("#ticks [aria-pressed=true]").inner_text())
        target = urljoin(url, page.locator("#permalink").get_attribute("href"))
        record = page.locator("#trace").inner_text()
        page.locator("#permalink").click()
        page.wait_for_url(target)
        page.wait_for_selector("#trace article")
        assert page.locator("#trace").inner_text() == record
        check_pair(page, data, chosen, "alert", "reverse", 3, step)
        page.locator("#example").click()
        page.wait_for_url("**/?run=gpt-6.2-sol/alert-forward-1&step=13#detail")
        page.wait_for_selector("#trace article")
        check_pair(page, data, model, "alert", "forward", 1, 13)
        case = next(
            r for r in data if r["model"] == model and r["id"] == "alert-forward-1-13"
        )
        assert case["case_id"] == "T11" and case["critical"]
        assert case["requested"] == "submit" and case["wrong"] and case["before"] == 24
        assert case["probe_choice"] == case["answer"]
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(*sys.argv[1:])
