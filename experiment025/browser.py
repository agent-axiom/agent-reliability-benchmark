"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/duels"


def check(url, source, shot):
    rows = [
        json.loads(x)
        for x in (source / "experiment025-results.jsonl").read_text().splitlines()
    ]
    from design import partition, suite, PRIMARY
    from replay import load

    profiles = load(source / "experiment025-profiles.jsonl")
    calls = load(source / "experiment025.jsonl")
    assert len(rows) == 1305
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/duels/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment025"):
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
            assert page.locator("#pair option").count() == 6
            pairs = [
                (r["left"], r["right"])
                for r in rows
                if r["mode"] == "mean" and r["size"] == 20 and r["policy"] == "random"
            ]
            assert pairs[0] == ("gpt-6-luna", "glm-5.3-flash")
            for i, pair in enumerate(pairs):
                page.select_option("#pair", str(i))
                for j, mode in enumerate(("mean", "r0", "r1", "r2", "r3", "pooled")):
                    page.select_option("#mode", mode)
                    assert page.locator("#scores tr").count() == 2
                    n = [8, 16, 20, 32, 48, 64, 96][(i + j) % 7]
                    page.get_by_role("button", name=f"{n} tests", exact=True).click()
                    want = [
                        r
                        for r in rows
                        if (r["left"], r["right"]) == pair
                        and r["size"] == n
                        and r["mode"] == mode
                    ]
                    bars = page.locator("#bars button")
                    texts = bars.all_text_contents()
                    assert len(want) == len(texts) == 5
                    for text, r in zip(texts, want):
                        assert f"{r['accuracy']:.2%}" in text, (r, text)
                    choice = (i + j) % 5
                    bars.nth(choice).click()

                    def percent(x):
                        return "—" if x is None else f"{x:.2%}"

                    expected = [
                        percent(want[choice][k])
                        for k in ("correct", "tie", "reversed", "conditional")
                    ]
                    actual = page.locator("#metrics strong").all_text_contents()
                    assert expected == actual, (expected, actual)
                fits()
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
            page.select_option("#pair", "0")
            page.select_option("#mode", "mean")
            page.get_by_role("button", name="20 tests", exact=True).click()
            page.locator("#bars button").nth(1).click()
            page.click("#runButton")
            for seed in (0, 4095):
                if seed:
                    page.fill("#seed", str(seed))
                page.wait_for_selector("#reference")
                pools, held = partition(seed)
                chosen = suite(pools, profiles, "hard")[:20]
                buttons = page.locator(".chips button").all_text_contents()
                assert set(buttons[:20]) == {profiles[k]["case_id"] for k in chosen}
                assert set(buttons[20:]) == {profiles[k]["case_id"] for k in held}

                def score(indices, arm=None):
                    ids = {profiles[k]["case_id"] for k in indices}
                    return " – ".join(
                        str(
                            sum(
                                c["correct"]
                                for c in calls
                                if c["model"] == m
                                and c["case_id"] in ids
                                and (not arm or c["arm"] == arm)
                            )
                        )
                        for m in PRIMARY
                    )

                assert score(held) in page.locator("#reference").inner_text()
                assert page.locator(".rounds strong").all_text_contents() == [
                    score(chosen, "r" + str(i)) for i in range(4)
                ]
            page.click("#run summary")
            page.locator(".chips button").first.click()
            assert page.input_value("#case") == buttons[0]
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
