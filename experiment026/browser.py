"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/abstain"


def check(url, source, shot):
    rows = [
        json.loads(x)
        for x in (source / "experiment026-results.jsonl").read_text().splitlines()
    ]
    from design import partition, suite, PRIMARY, decisions
    from replay import load

    profiles = load(source / "experiment026-profiles.jsonl")
    calls = load(source / "experiment026.jsonl")
    assert len(rows) == 504
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/abstain/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment026"):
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
            page.wait_for_selector("#bars button", timeout=45000)
            fits()
            assert page.locator("#case option").count() == 128
            assert page.locator("#map button").count() == 128
            if shot and width == 1360:
                page.screenshot(path=shot)
            assert page.locator("#pair option").count() == 6
            pairs = [
                (r["left"], r["right"])
                for r in rows
                if r["mode"] == "full"
                and r["size"] == 20
                and r["policy"] == "hard"
                and r["rule"] == "pooled"
            ]
            assert pairs[0] == PRIMARY
            for i, pair in enumerate(pairs):
                page.select_option("#pair", str(i))
                for policy in ("hard", "random"):
                    page.select_option("#policy", policy)
                    for j, n in enumerate([8, 16, 20, 32, 48]):
                        page.get_by_role(
                            "button", name=f"{n} tests", exact=True
                        ).click()
                        want = [
                            r
                            for r in rows
                            if (r["left"], r["right"]) == pair
                            and r["mode"] == "full"
                            and r["size"] == n
                            and r["policy"] == policy
                        ]
                        bars = page.locator("#bars button")
                        texts = bars.all_text_contents()
                        assert len(want) == len(texts) == 7
                        for text, r in zip(texts, want):
                            for col in ("coverage", "risk"):
                                value = r[col]
                                assert (
                                    "—" if value is None else f"{value:.2%}"
                                ) in text, (r, text)
                        choice = (i + j) % 7
                        bars.nth(choice).click()
                        expected = [
                            f"{want[choice][k]:,}"
                            for k in ("correct", "deferred", "wrong", "picks_on_ties")
                        ]
                        actual = page.locator("#metrics strong").all_text_contents()
                        assert expected == actual, (expected, actual)
                fits()
            for key, value in [("Home", "0.00"), ("End", "100.00")]:
                page.press("#penalty", key)
                assert page.locator("#projects strong").last.inner_text() == value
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
            page.select_option("#policy", "hard")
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
                margins = []
                for j in range(4):
                    a, b = map(int, score(chosen, f"r{j}").split(" – "))
                    margins.append(a - b)
                pick = decisions(margins, 1)["three"]
                expected = {1: "GLM-5.3 Flash", -1: "GLM-5.3", 0: "Defer"}[pick]
                assert (
                    page.locator("#decision").inner_text().split(" · ")[1] == expected
                )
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
