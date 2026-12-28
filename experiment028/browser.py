"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/prior"


def check(url, source, shot):
    rows = [
        json.loads(x)
        for x in (source / "experiment028-results.jsonl").read_text().splitlines()
    ]
    from design import GROUPS, CLOUD, history, select, SIZES, POLICIES
    from replay import load, decide, matrices

    profiles = load(source / "experiment028-profiles.jsonl")
    calls = load(source / "experiment028.jsonl")
    assert len(rows) == 140
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/prior/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment028"):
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
            assert page.locator("#pair option").count() == 7
            for i, g in enumerate(GROUPS):
                page.select_option("#pair", str(i))
                for j, n in enumerate(SIZES):
                    page.get_by_role("button", name=f"{n} tests", exact=True).click()
                    want = [
                        r
                        for r in rows
                        if r["candidates"] == [CLOUD[m] for m in g] and r["size"] == n
                    ]
                    bars = page.locator("#bars button")

                    def verify(msg, r, k):
                        got = float(msg.split()[0].strip("$%"))
                        expected = r[k] * (100 if k in ("accuracy", "best_rate") else 1)
                        assert abs(got - expected) < (
                            0.000051 if k == "cost_usd" else 0.00501
                        ), (msg, k, expected)

                    for metric in (
                        "gain_pp",
                        "regret_pp",
                        "accuracy",
                        "best_rate",
                        "cost_usd",
                    ):
                        page.select_option("#metric", metric)
                        texts = bars.locator("span").all_text_contents()
                        assert len(texts) == len(want) == 5
                        for text, r in zip(texts, want):
                            verify(text, r, metric)
                    choice = (i + j) % 5
                    bars.nth(choice).click()
                    for k, msg in zip(
                        ("gain_pp", "regret_pp", "best_rate", "cost_usd"),
                        page.locator("#metrics strong").all_text_contents(),
                        strict=True,
                    ):
                        verify(msg, want[choice], k)
                fits()
            page.locator("#map button").first.click()
            assert page.locator("#case").input_value() == "P001"
            page.click("#trace")
            page.wait_for_selector("#responses div")
            page.select_option("#case", "P128")
            assert page.locator("#responses div").count() == 11
            assert page.locator("#responses .good,#responses .miss").count() == 28
            assert page.locator("#answers .hit").count() == 1
            assert "/agno-agi/agno/blob/" in page.locator(
                "#caseinfo a"
            ).last.get_attribute("href")
            fits()
            page.select_option("#pair", "0")
            page.get_by_role("button", name="20 tests", exact=True).click()
            page.locator("#bars button").nth(3).click()
            page.click("#runButton")
            _, hits, costs = matrices(calls)
            prior, prices = history()
            for seed in [0, 4095]:
                page.fill("#seed", str(seed))
                truth, values, _, draws, held = decide(
                    seed, 20, profiles, hits, costs, prior, prices
                )
                for j, plan in enumerate(POLICIES):
                    page.locator("#bars button").nth(j).click()
                    ref = page.locator(f'#reference[data-seed="{seed}"]')
                    ref.wait_for()
                    assert (
                        ref.get_attribute("data-pick")
                        == CLOUD[select(GROUPS[0], values[plan], prices)]
                    )
                    assert page.locator(".rounds strong").count() == 4
                    for msg, correct in zip(
                        page.locator(".rounds strong").all_text_contents(), truth
                    ):
                        assert (
                            abs(float(msg.strip("%")) - 100 * correct / 128) < 0.00501
                        )
                    chosen = draws.get("weighted" if plan == "blend" else plan, [])
                    buttons = page.locator(".chips button").all_text_contents()
                    assert buttons == [
                        profiles[k]["case_id"] for k in [v[0] for v in chosen] + held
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
