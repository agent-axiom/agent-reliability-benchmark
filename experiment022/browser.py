"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/sample-size"


def check(url, source, shot):
    rows = [
        json.loads(x)
        for x in (source / "experiment022-curves.jsonl").read_text().splitlines()
    ]
    assert len(rows) == 24
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/sample-size/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment022"):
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
            for mode in ("original", "shift", "rotated"):
                page.select_option("#mode", mode)
                assert page.locator("#transfer div").count() == 4
                for i, r in enumerate(x for x in rows if x["mode"] == mode):
                    page.locator("#bars button").nth(i).click()
                    actual = page.locator("#metrics strong").all_text_contents()
                    assert actual == [
                        f"{r['near'] * 100:.1f}%",
                        f"{r['exact'] * 100:.1f}%",
                        f"{r['regret_pp']:.2f} pp",
                        f"{r['tied'] * 100:.1f}%",
                    ], (r, actual)
                    assert page.locator("#scores tr").count() == 10
                fits()
            page.select_option("#measure", "exact")
            assert (
                page.locator("#bars button").last.get_attribute("aria-label")
                == f"96 tests, {rows[-1]['exact'] * 100:.1f}% success"
            )
            page.click("#trace")
            page.wait_for_selector("#answers div")
            page.select_option("#case", "D128")
            assert page.locator("#answers div").count() == 10
            assert page.locator("#choices .hit").count() == 1
            assert "/agno-agi/agno/blob/" in page.locator(
                "#source a"
            ).last.get_attribute("href")
            fits()
            if shot and width == 1360:
                page.reload()
                page.wait_for_selector("#bars button")
                page.screenshot(path=shot)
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
