"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/selection"


def check(url, source, shot):
    summary = [
        json.loads(line)
        for line in (source / "experiment021-summary.jsonl").read_text().splitlines()
    ]
    splits = [
        json.loads(line)
        for line in (source / "experiment021-splits.jsonl").read_text().splitlines()
    ]
    assert len(summary) == 5 and len(splits) == 1280
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/selection/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment021"):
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
            page.wait_for_selector("#models button", timeout=60000)
            fits()
            assert page.locator("#split option").count() == 256
            for p in summary:
                page.select_option("#env", p["environment"])
                assert page.locator("#metrics strong").all_text_contents() == [
                    f"{p[k]:.3f}"
                    for k in ("reference_loss", "matched_loss", "verify_cost")
                ]
                assert page.locator("#models button").count() == 10
                assert page.locator("#share tr").count() == 10
                assert page.locator("#reveal").is_disabled()
                assert page.locator("#result").is_hidden()
                page.select_option("#split", "S256")
                assert page.locator("#next").is_disabled()
                page.locator("#prev").click()
                assert page.locator("#split").input_value() == "S255"
                page.locator("#next").click()
                page.select_option("#split", "S001")
                assert page.locator("#prev").is_disabled()
                r = next(
                    t
                    for t in splits
                    if t["environment"] == p["environment"] and t["split_id"] == "S001"
                )
                assert all(
                    v == "—"
                    for v in page.locator("#models td:last-child").all_text_contents()
                )
                page.locator("#models button").first.click()
                page.locator("#reveal").click()
                assert page.locator("#picks strong").all_text_contents() == [
                    f"{r[k]:.3f}" for k in ("reference_loss", "matched_loss")
                ]
                assert page.locator("#models tr.active button").is_disabled()
                assert page.locator("#tiles button").count() == 16
                assert (
                    min(
                        map(
                            float,
                            page.locator("#models td:last-child").all_text_contents(),
                        )
                    )
                    == r["hindsight_loss"]
                )
                page.locator("#tiles button").last.click()
                assert r["held_out"].split()[-1] in page.locator("#trace").inner_text()
                page.locator("#trace summary").click()
                assert page.locator("#trace li").count() == 4
                fits()
                page.locator("#reveal").click()
                assert page.locator("#result").is_hidden()
            if shot and width == 1360:
                page.select_option("#env", "no_fallback")
                page.locator("#models button").first.click()
                page.locator("#reveal").click()
                page.screenshot(path=shot, full_page=True)
            print(width, "OK", flush=True)
        page.select_option("#env", "short")
        page.select_option("#split", "S162")
        page.locator("#models button").last.click()
        page.locator("#reveal").click()
        before = page.locator("#outcome").inner_text()
        page.reload()
        page.wait_for_selector("#outcome")
        assert page.locator("#outcome").inner_text() == before
        page.get_by_role(
            "link", name="Inspect the two T11 errors in split S033"
        ).click()
        page.wait_for_selector("#trace b")
        assert "T11" in page.locator("#trace b").inner_text()
        assert page.locator("#tiles .wrong").count() == 2
        assert "21.500" in page.locator("#outcome").inner_text()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--source", type=Path, default=LAB)
    parser.add_argument("--shot")
    args = parser.parse_args()
    check(args.url, args.source, args.shot)
