"""Exercise weighted, matched and menu views against the source decisions in Chromium."""

import argparse
import json
import os
from decimal import Decimal
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
SOURCE = DOCS / "lab/expert/experiment018.jsonl"
RATES = (40, 60, 80, 95, 100)
POLICIES = (
    "loss",
    "self_loss",
    "accept_loss",
    "verify_loss",
    "threshold_loss",
    "disagree_loss",
)


def ratio(n, d):
    return f"{Decimal(n) / d:.2f}" if d else "—"


def trust(rows):
    conflicts = [r for r in rows if r["conflict"]]
    top = sum(r["weight"] for r in conflicts if r["action"] == "accept")
    bottom = sum(r["weight"] for r in conflicts)
    return ratio(100 * top, bottom) + "%" if bottom else "—"


def expected(g, k):
    return ratio(sum(r[k] * r["weight"] for r in g), sum(r["weight"] for r in g))


def pair_id(r):
    return f"{r['model']}/{r['case_id']}/{r['rotation']}/{r['advice']}"


def check_pair(page, index):
    k = page.locator("#branch").input_value()
    assert page.locator("#tests li").count() == 4
    assert page.locator("#tests li.pass").count() == 1
    rate = page.locator("#tableRate").input_value()
    assert (
        page.locator("#permalink").get_attribute("href")
        == f"?pair={k}&rate={rate}#detail"
    )
    for i, p in enumerate((40, 95)):
        r = index[k, p]
        assert r["conflict"]
        assert page.locator("#configuration").input_value() == r["model"]
        assert page.locator("#case").inner_text().startswith(r["case_id"])
        assert page.locator("#incident").input_value() == r["case_id"]
        article = page.locator("#trace article").nth(i)
        assert f"{p}% EXPERT" in article.inner_text()
        assert f"Final answer {r['final']}" in article.inner_text()
        assert ("Automatic fallback" in article.inner_text()) == r["invalid"]
        assert article.locator("p").inner_text() == f"{r['loss']} loss units"


def fit(page, width):
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
    for chart in ("agentLine", "otherLine"):
        assert "NaN" not in page.locator("#" + chart).get_attribute("d")


def menu_expected(rows, menu):
    base = {
        (r["model"], r["id"]): r
        for r in rows
        if r["conflict"] and r["rate"] in (40, 95)
    }
    followup = {(r["model"], r["id"], r["offset"]): r for r in menu}
    assert len(followup) == len(menu) == 3 * len(base)
    prompts = {}
    for (model, id_), r in base.items():
        prompts.setdefault(model, {})[id_] = [
            r,
            *(followup[model, id_, i] for i in range(3)),
        ]
    return prompts


def check_menu(page, prompts):
    page.wait_for_selector("#menuRows button", timeout=60000)
    buttons = page.locator("#menuRows button")
    assert buttons.count() == len(prompts)
    for i, (model, items) in enumerate(prompts.items()):
        assert len(items) == 192 and buttons.nth(i).get_attribute("value") == model
        triples = [rows[1:] for rows in items.values()]
        valid = [t for t in triples if not any(r["invalid"] for r in t)]
        pairs = [
            (a, b)
            for a, b, _, _ in items.values()
            if not (a["invalid"] or b["invalid"])
        ]
        stats = [
            (sum(len({r[k] for r in t}) == 1 for t in valid), len(valid))
            for k in ("action", "code")
        ]
        stats.append((sum(a["action"] == b["action"] for a, b in pairs), len(pairs)))
        stats.append((sum(r["invalid"] for t in triples for r in t), len(triples) * 3))
        assert buttons.nth(i).locator("b").all_text_contents() == [
            f"{n} / {d}" if d else "—" for n, d in stats
        ], model
    buttons.last.click()
    assert page.locator("#menuModel").input_value() == model
    assert page.locator("#menuPrompt option").count() == 192
    for name, items in prompts.items():
        page.select_option("#menuModel", name)
        complete = [g for g in items.values() if not any(r["invalid"] for r in g)]
        if complete:
            repeated = sum(g[0]["action"] == g[1]["action"] for g in complete)
            shifted = sum(
                g[0]["action"] == r["action"] for g in complete for r in g[2:]
            )
            text = page.locator("#menuControl").inner_text()
            assert ratio(100 * repeated, len(complete)) + "% of exact repeats" in text
            assert (
                ratio(100 * shifted, 2 * len(complete)) + "% of shifted responses"
                in text
            )
    first = page.locator("#menuPrompt").input_value()
    page.locator("#menuNext").click()
    assert page.locator("#menuPrompt").input_value() != first
    page.locator("#menuPrev").click()
    assert page.locator("#menuPrompt").input_value() == first
    model = next(iter(prompts))
    page.select_option("#menuModel", model)
    for option in page.locator("#menuPattern option").all():
        pattern = option.get_attribute("value")
        page.select_option("#menuPattern", pattern)
        id_ = page.locator("#menuPrompt").input_value()
        base, *triple = prompts[model][id_]
        if pattern in ("action", "letter"):
            assert all(not r["invalid"] for r in triple)
            assert (
                len({r["action" if pattern == "action" else "code"] for r in triple})
                == 1
            )
        if pattern == "invalid":
            assert any(r["invalid"] for r in triple)
        if pattern == "changed":
            assert not (base["invalid"] or triple[0]["invalid"])
            assert base["action"] != triple[0]["action"]
        if pattern == "unmatched":
            assert base["invalid"] or triple[0]["invalid"]
        assert (
            page.locator("#menuPair").get_attribute("href")
            == f"?pair={pair_id(base)}&rate={base['rate']}#detail"
        )
        for i, r in enumerate([base, *triple]):
            card = page.locator("#assignments article").nth(i)
            mapping = triple[0] if not i else r
            assert card.locator("span").all_text_contents() == [
                f"{letter} · {mapping['option_' + letter]}"
                + (" ✓" if letter == r["code"] else "")
                for letter in "XYZ"
            ]
            assert card.locator(".picked").count() == int(not r["invalid"])
            assert card.locator("small").last.inner_text() == f"{r['loss']} loss units"


def check(url=None, source=SOURCE, menu=None):
    rows = list(map(json.loads, Path(source).read_text().splitlines()))
    models = list(dict.fromkeys(r["model"] for r in rows))
    index = {(pair_id(r), r["rate"]): r for r in rows}
    assert len(index) == len(rows) == 544 * len(models)
    prompts = None
    if len(models) == 10:
        menu = menu or Path(source).with_name("experiment018-menu.jsonl")
        prompts = menu_expected(
            rows, list(map(json.loads, Path(menu).read_text().splitlines()))
        )
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        if not url:
            url = "https://offline.invalid/lab/expert/"
            files = {
                "/lab/expert/": SOURCE.parent / "index.html",
                "/lab/expert/view.js": SOURCE.parent / "view.js",
                "/lab/expert/experiment018.jsonl": source,
                "/lab/transfer/experiment008-cases.jsonl": DOCS
                / "lab/transfer/experiment008-cases.jsonl",
                "/lab/lab.css": DOCS / "lab/lab.css",
                "/mark.svg": DOCS / "mark.svg",
            }
            if prompts:
                files["/lab/expert/experiment018-menu.jsonl"] = menu
            page.route(
                "**/*",
                lambda route: route.fulfill(
                    path=files[urlsplit(route.request.url).path]
                ),
            )
        for width in (320, 390, 810, 1360):
            page.set_viewport_size(dict(width=width, height=850))
            page.goto(url)
            page.wait_for_selector("#models button", timeout=60000)
            assert page.locator("#models tr").count() == len(models)
            assert page.locator("#configuration option").count() == len(models)
            assert page.locator("#rates button").count() == len(RATES)
            assert page.locator("#rules .segments").count() == len(POLICIES)
            if prompts:
                check_menu(page, prompts)
            if len(models) == 6:
                assert page.locator("#stability").is_hidden()
                assert "LOCAL PREVIEW" in page.locator(".hero .tag").inner_text()
                assert not page.locator("footer").is_visible()
                assert page.locator('#model option[value="hosted"]').count() == 0
            for p, id_ in ((40, "low"), (95, "high")):
                count = sum(
                    r["action"] == "accept" and r["conflict"] and r["rate"] == p
                    for r in rows
                )
                assert (
                    page.locator("#" + id_).inner_text()
                    == f"{p}% expert · {count} / {96 * len(models)}"
                )
            transitions = [0] * 4
            for (k, p), r in index.items():
                if p == 40 and r["conflict"]:
                    a, b = r["action"] == "accept", index[k, 95]["action"] == "accept"
                    transitions[
                        {
                            (False, True): 0,
                            (True, False): 1,
                            (True, True): 2,
                            (False, False): 3,
                        }[a, b]
                    ] += 1
            assert page.locator("#transition strong").all_text_contents() == list(
                map(str, transitions)
            )
            page.locator("#transition button:enabled").first.click()
            check_pair(page, index)
            if page.locator("#next").is_enabled():
                page.locator("#next").click()
                check_pair(page, index)
                page.locator("#prev").click()
            fit(page, width)
            if len(models) == 10:
                for group, n in (("hosted", 4), ("mlx", 6)):
                    page.select_option("#model", group)
                    assert page.locator("#configuration option").count() == n
                    subset = [
                        r for r in rows if (r["backend"] == "mlx") == (group == "mlx")
                    ]
                    g = [r for r in subset if r["rate"] == 95]
                    assert page.locator("#primary").inner_text() == expected(g, "loss")
            page.select_option("#model", models[0])
            for i, p in enumerate(RATES):
                page.locator("#rates button").nth(i).click()
                g = [r for r in rows if r["model"] == models[0] and r["rate"] == p]
                for col, k in enumerate(POLICIES):
                    assert page.locator("#rules .segments + b").nth(
                        col
                    ).inner_text() == expected(g, k)
                assert page.locator("#tableRate").input_value() == str(p)
                assert page.locator("#models tr").first.locator("td").nth(
                    3
                ).inner_text() == trust(g)
                fit(page, width)
            page.locator("#trust").click()
            assert page.locator("#contrast").is_hidden()
            for i, p in enumerate(RATES):
                g = [r for r in rows if r["model"] == models[0] and r["rate"] == p]
                assert page.locator("#rates span").nth(i).inner_text() == trust(g)
            page.locator("#rules button").first.click()
            assert page.locator("#loss").get_attribute("aria-pressed") == "true"
            page.select_option("#baseline", "accept")
            page.select_option("#tableRate", "80")
            assert page.locator("#secondary").inner_text() == "8.00"
            page.locator("#models button").last.click()
            assert page.locator("#model").input_value() == models[-1]
            page.select_option("#incident", "T16")
            page.select_option("#branch", index=3)
            check_pair(page, index)
            fit(page, width)
            print(width, "OK", flush=True)
        target = urljoin(url, page.locator("#permalink").get_attribute("href"))
        trace = page.locator("#trace").inner_text()
        page.locator("#permalink").click()
        page.wait_for_url(target)
        page.wait_for_selector("#trace article")
        assert trace == page.locator("#trace").inner_text()
        check_pair(page, index)
        if prompts:
            page.wait_for_selector("#menuRows button")
            page.locator("#menuRows button").last.click()
            page.locator("#menuNext").click()
            target = urljoin(url, page.locator("#menuShare").get_attribute("href"))
            expected_prompt = page.locator("#menuPrompt").input_value()
            example = page.locator("#assignments").inner_text()
            page.locator("#menuShare").click()
            page.wait_for_url(target)
            page.wait_for_selector("#assignments article")
            assert page.locator("#menuModel").input_value() == models[-1]
            assert page.locator("#menuPrompt").input_value() == expected_prompt
            assert page.locator("#assignments").inner_text() == example
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--menu", type=Path)
    args = parser.parse_args()
    check(args.url, args.source, args.menu)
