"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/trust"


def check(url, source, shot):
    scores = [
        json.loads(line)
        for line in (source / "experiment020-scores.jsonl").read_text().splitlines()
    ]
    assert len(scores) == 170
    comparisons = [
        json.loads(line)
        for line in (source / "experiment020-comparisons.jsonl")
        .read_text()
        .splitlines()
    ]
    assert len(comparisons) == 33
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/trust/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment020"):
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
            page.wait_for_selector("#scores button", timeout=45000)
            fits()
            assert page.locator("#chart path").count() == 10
            assert page.locator("#dots i").count() == 45
            if shot and width == 1360:
                page.screenshot(path=shot, full_page=True)
            for c in comparisons:
                page.select_option("#arm", c["arm"])
                if c["arm"] != "repeat":
                    page.select_option("#parser", c["parser"])
                    page.select_option("#cost", str(c["penalty"]))
                page.select_option("#omit", c["omit"])
                assert (
                    page.locator("#summary")
                    .inner_text()
                    .startswith(str(c["reversed"]) + " of 45 pairs reversed")
                )
                if c["omit"] == "none":
                    want = sorted(
                        [
                            s
                            for s in scores
                            if all(s[k] == c[k] for k in ("arm", "parser", "penalty"))
                        ],
                        key=lambda s: s["rank"],
                    )
                    actual = page.locator("#scores tr").evaluate_all(
                        "rows=>rows.map(tr=>Array.from(tr.cells,c=>c.textContent).slice(1))"
                    )
                    assert len(actual) == len(want) == 10
                    for cells, s in zip(actual, want, strict=True):
                        assert cells[0].split(" → ")[1] == str(s["rank"])
                        assert cells[1].split(" → ")[1] == f"{s['mean_loss']:.2f}"
                        assert list(map(int, cells[2:])) == [
                            s[k] for k in ("correct", "wrong", "verified", "failed")
                        ]
            assert page.locator("#cases button").count() == 30
            page.locator("#reset").click()
            assert page.locator("#cases button").count() == 32
            page.locator("#sweep summary").click()
            assert page.locator("#grid button").count() == 160
            page.locator("#grid button").last.click()
            assert page.locator("#arm").input_value() == "hint32"
            assert page.locator("#parser").input_value() == "compatible"
            assert page.locator("#cost").input_value() == "40"
            page.locator("#chart button").first.click()
            page.locator("#cases button").last.click()
            assert "T16 · 95%" in page.locator("#detail").inner_text()
            page.locator("#detail summary").click()
            assert page.locator("#detail li").count() == 4
            fits()
            print(width, "OK", flush=True)
        before = page.locator("#detail .pair").inner_text()
        page.reload()
        page.wait_for_selector("#scores button")
        assert before == page.locator("#detail .pair").inner_text()
        page.locator("#phi a").click()
        page.wait_for_selector("#detail .pair")
        assert "T04 · 40%" in page.locator("#detail").inner_text()
        assert page.locator("#parser").input_value() == "compatible"
        if source == LAB:
            assert page.locator("#detail article h3").all_text_contents() == [
                "failed · 8 units",
                "wrong · 40 units",
            ]
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--source", type=Path, default=LAB)
    parser.add_argument("--shot")
    args = parser.parse_args()
    check(args.url, args.source, args.shot)
