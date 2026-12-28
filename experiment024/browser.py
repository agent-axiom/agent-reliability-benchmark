"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/curation"


def check(url, source, shot):
    rows = [
        json.loads(x)
        for x in (source / "experiment024-results.jsonl").read_text().splitlines()
    ]
    assert len(rows) == 230
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/curation/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment024"):
                    f = source / f.name
                assert f.resolve().is_relative_to(DOCS) or f.resolve().is_relative_to(
                    source.resolve()
                )
                route.fulfill(path=f)

            page.route("**/*", local)

        def fits():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not page.locator("main").get_by_text("NaN").count()

        for width in (320, 390, 810, 1360):
            page.set_viewport_size({"width": width, "height": 980})
            page.goto(url)
            page.wait_for_selector("#scores tr", timeout=45000)
            fits()
            assert page.locator("#case option").count() == 128
            assert page.locator("#map button").count() == 128
            if shot and width == 1360:
                page.screenshot(path=shot)
            for mode in ("mean", "r0", "r1", "r2", "r3", "pooled"):
                page.select_option("#mode", mode)
                assert page.locator("#scores tr").count() == 4
                assert page.locator("#sizes button").count() == 7
                for n in [8, 16, 20, 32, 48, 64, 96]:
                    page.get_by_role("button", name=f"{n} tests", exact=True).click()
                    subset = [r for r in rows if r["mode"] == mode and r["size"] == n]
                    buttons = page.locator("#bars button")
                    assert buttons.count() == len(subset) == 5
                    for j, r in enumerate(subset):
                        assert f"{r['near']:.2%}" in buttons.nth(j).inner_text()
                        if n == 20 and (width == 1360 or j == 1):
                            buttons.nth(j).click()
                            actual = page.locator("#metrics strong").all_text_contents()
                            assert actual == [
                                f"{r['near']:.2%}",
                                f"{r['exact']:.2%}",
                                f"{r['regret_pp']:.2f} pp",
                                f"{r['tied']:.2%}",
                            ], (actual, r)
                            assert page.locator(
                                "#projects strong"
                            ).all_text_contents() == [
                                f"{t['near']:.2%}"
                                for t in rows
                                if t["mode"].startswith("omit_")
                                and t["policy"] == r["policy"]
                            ]
                fits()
            page.select_option("#metric", "exact")
            ref = next(r for r in rows if r["mode"] == "pooled" and r["size"] == 96)
            assert (
                f"{ref['exact']:.2%}"
                in page.locator("#bars button[aria-pressed=true]").inner_text()
            )
            page.locator("#map button").first.click()
            assert page.locator("#case").input_value() == "C001"
            page.click("#trace")
            page.wait_for_selector("#responses div")
            page.select_option("#case", "C128")
            assert page.locator("#responses div").count() == 11
            assert page.locator("#responses .good,#responses .miss").count() == 28
            assert page.locator("#answers .hit").count() == 1
            assert "/agno-agi/agno/blob/" in page.locator(
                "#caseinfo a"
            ).last.get_attribute("href")
            fits()
            print(width, "OK")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--source", type=Path, default=LAB)
    parser.add_argument("--shot")
    args = parser.parse_args()
    check(args.url, args.source, args.shot)
