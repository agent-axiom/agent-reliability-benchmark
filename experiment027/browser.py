"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/bias"


def check(url, source, shot):
    rows = [
        json.loads(x)
        for x in (source / "experiment027-results.jsonl").read_text().splitlines()
    ]
    from design import partition, strata, sample, PRIMARY, SIZES, POLICIES
    from replay import load, totals, counts

    profiles = load(source / "experiment027-profiles.jsonl")
    calls = load(source / "experiment027.jsonl")
    assert len(rows) == 150
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/bias/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment027"):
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
                if r["mode"] == "full" and r["size"] == 20 and r["policy"] == "hard"
            ]
            assert pairs[0] == PRIMARY
            for i, pair in enumerate(pairs):
                page.select_option("#pair", str(i))
                for j, n in enumerate(SIZES):
                    page.get_by_role("button", name=f"{n} tests", exact=True).click()
                    want = [
                        r
                        for r in rows
                        if (r["left"], r["right"]) == pair
                        and r["mode"] == "full"
                        and r["size"] == n
                    ]
                    bars = page.locator("#bars button")
                    for metric in ["bias_pp", "mae_pp", "rmse_pp", "accuracy"]:
                        page.select_option("#metric", metric)
                        texts = bars.locator("span").all_text_contents()
                        assert len(want) == len(texts) == 5
                        for text, r in zip(texts, want):
                            got = float(text.split()[0].strip("%"))
                            assert (
                                abs(
                                    got
                                    - r[metric] * (100 if metric == "accuracy" else 1)
                                )
                                < 0.00501
                            ), (r, text)
                    choice = (i + j) % 5
                    bars.nth(choice).click()
                    actual = page.locator("#metrics strong").all_text_contents()
                    for k, v in zip(
                        ["estimate_pp", "pool_pp", "mae_pp", "accuracy"],
                        actual,
                        strict=True,
                    ):
                        assert (
                            abs(
                                float(v.split()[0].strip("%"))
                                - want[choice][k] * (100 if k == "accuracy" else 1)
                            )
                            < 0.00501
                        )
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
            page.get_by_role("button", name="20 tests", exact=True).click()
            page.locator("#bars button").nth(3).click()
            page.click("#runButton")
            diff, denom = next(
                (x, y) for key, x, y in counts(calls) if key == (*PRIMARY, "full")
            )
            for seed in (0, 4095):
                if seed:
                    page.fill("#seed", str(seed))
                page.wait_for_selector("#reference")
                pools, held = partition(seed)
                groups = strata(seed, pools, profiles)
                for j, policy in enumerate(POLICIES):
                    page.locator("#bars button").nth(j).click()
                    page.wait_for_selector("#reference")
                    chosen = list(sample(groups, 20, policy))
                    buttons = page.locator(".chips button").all_text_contents()
                    assert buttons[:20] == [
                        profiles[k]["case_id"] for k, _, _ in chosen
                    ]
                    assert buttons[20:] == [profiles[k]["case_id"] for k in held]

                    def raw(indices):
                        return [(k, 1, 0) for k in indices]

                    expected = [
                        raw([k for k, _, _ in chosen]),
                        chosen,
                        raw(sum(pools, [])),
                        raw(held),
                    ]
                    for txt, items in zip(
                        page.locator(".rounds strong").all_text_contents(),
                        expected,
                        strict=True,
                    ):
                        a, b = totals(diff, denom, items)
                        assert abs(float(txt.split()[0]) - 100 * a / b) < 0.00501, (
                            txt,
                            a,
                            b,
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
