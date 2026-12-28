"""Compare the live or local lab with the release at four viewport widths."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = DOCS / "lab/interface-bias"


def check(url, source, shot):
    scores = [
        json.loads(line)
        for line in (source / "experiment019-scores.jsonl").read_text().splitlines()
    ]
    assert len(scores) == 50
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/interface-bias/"

            def local(route):
                path = urlsplit(route.request.url).path.lstrip("/")
                f = DOCS / path
                if f.is_dir():
                    f = f / "index.html"
                if f.name.startswith("experiment019"):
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
            page.wait_for_selector("#matrix button", timeout=60000)
            assert page.locator("#matrix button").count() == 60
            assert page.locator("#example .picked").all_text_contents() == [
                "Z verify",
                "Z self",
                "Z accept",
            ]
            fits()
            assert page.locator("#before").inner_text() == "0 / 224"
            assert page.locator("#after").inner_text() == "158 / 224"
            assert "16.21" in page.locator("#newCost").inner_text()
            page.select_option("#fixCase", "T16-95")
            assert page.locator("#braceRows div").count() == 6
            assert "case=T16" in page.locator("#original").get_attribute("href")
            if shot and width == 1360:
                page.screenshot(path=shot)
            for k in ("Hosted", "MLX", ""):
                page.select_option("#group", k)
                assert (
                    page.locator("#matrix button").count()
                    == {"Hosted": 25, "MLX": 35, "": 60}[k]
                )
            for metric in (
                "stable",
                "pair",
                "cross",
                "free",
                "coverage",
                "fallback",
                "repeat",
                "shift",
                "loss",
            ):
                page.select_option("#metric", metric)
                cells = page.locator(
                    "#matrix tbody tr:not(.summary) button"
                ).all_text_contents()
                assert len(cells) == 50
                for s, cell in zip(scores, cells, strict=True):
                    fields = {
                        "stable": ("stable", "prompts"),
                        "pair": ("pair_matches", "prompts"),
                        "cross": ("cross_matches", "cross_n"),
                        "free": ("stable_free_correct", "prompts"),
                        "coverage": ("valid", "decisions"),
                        "loss": ("loss", "decisions"),
                        "fallback": ("fallback", "decisions"),
                        "repeat": ("repeated", "repeat_n"),
                        "shift": ("shifted", "repeat_n"),
                    }
                    key, d = fields[metric]
                    if not s[d] or metric == "stable" and s["mode"] == "vote":
                        assert cell == "—"
                    else:
                        pct = metric != "loss"
                        value = (
                            s[key]
                            * (100 if pct else 1)
                            / s[d]
                            / (5 if metric == "shift" else 1)
                        )
                        assert abs(float(cell.rstrip("%")) - value) < (
                            0.05001 if pct else 0.00501
                        ), (s["model"], key, cell)
                fits()
            page.locator("#matrix button").last.click()
            assert page.locator("#model").input_value() == scores[-1]["model"]
            page.locator("#picked button").click()
            page.select_option("#model", "Qwen3-1.7B-4bit")
            for mode in ("name", "json", "letter", "tool", "vote"):
                page.locator("#modes button[value=" + mode + "]").click()
                assert page.locator("#panels .ballot").count() == 6
                assert page.locator("#panels .vote").count() == (
                    2 if mode == "vote" else 0
                )
                if mode == "tool":
                    assert (
                        "Stable choice · verify"
                        in page.locator("#outcome").inner_text()
                    )
                if mode == "vote":
                    assert (
                        page.locator("#panels .vote").all_text_contents()
                        == ["No majority → auto check · loss 8"] * 2
                    )
                fits()
            page.select_option("#rate", "95")
            page.locator("#next").click()
            assert page.locator("#case").input_value() == "T02"
            page.locator("#prev").click()
            page.select_option("#case", "T16")
            assert page.locator("#next").is_disabled()
            page.locator("#evidence summary").click()
            assert page.locator("#evidence li").count() == 4
            fits()
            print(width, "OK", flush=True)
        link = urljoin(url, page.locator("#share").get_attribute("href"))
        before = page.locator("#panels").inner_text()
        page.goto(link)
        page.wait_for_selector("#panels .vote")
        assert (
            page.locator("#case").input_value() == "T16"
            and page.locator("#rate").input_value() == "95"
        )
        assert page.locator("#panels").inner_text() == before
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--source", type=Path, default=LAB)
    parser.add_argument("--shot")
    args = parser.parse_args()
    check(args.url, args.source, args.shot)
