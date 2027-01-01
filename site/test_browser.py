"""Offline Chromium test with mocked network. Run with Playwright installed."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from build_assets import build

base = "https://reliability.kosarevsky.dev"
source = Path(__file__).resolve().parents[1] / "docs"


def check(browser, width, docs):
    page = browser.new_page(viewport={"width": width, "height": 940}, locale="ru-RU")
    errors, requests, events = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def route(r):
        from urllib.parse import urlparse

        path = urlparse(r.request.url).path
        if path == "/api/event":
            events.append(r.request.post_data_json)
            r.fulfill(status=204)
        elif path == "/api/request":
            requests.append(r.request.post_data_json)
            r.fulfill(status=503 if len(requests) == 1 else 204)
        else:
            file = docs / (path.strip("/") or "index.html")
            if file.is_file():
                r.fulfill(path=file)
            else:
                r.fulfill(status=404)

    page.route("**/*", route)
    page.goto(base + "/?utm_source=hf_blog&utm_campaign=arb021&utm_content=demo#demo")
    assert not errors, errors
    assert page.get_attribute("html", "lang") == "en"
    assert page.inner_text("#price") == "$290"
    share = page.locator(".hero a[data-home-share]")
    intent = share.get_attribute("href")
    archive = page.locator("#experiments details")
    labs = page.locator("#experiments a")
    assert labs.count() > 1
    assert page.locator("#experiments a:visible").count() == 1
    descriptions = page.locator("#experiments [data-experiment]")
    visible = page.locator("#experiments [data-experiment]:visible")
    toggle = page.get_by_role("checkbox", name="Show descriptions")
    assert descriptions.count() == labs.count() and visible.count() == 0
    english = descriptions.all_text_contents()
    assert all(english)
    toggle.press("Space")
    assert visible.count() == 1
    links = labs.evaluate_all("els => els.map(el => new URL(el.href).pathname)")
    assert len(links) == len(set(links))
    assert all((docs / path.lstrip("/") / "index.html").is_file() for path in links)
    archive.locator("summary").press("Enter")
    original = labs.all_text_contents()
    for lang in ["en", "ru"]:
        if lang == "ru":
            page.click("#lang")
            assert page.inner_text("#price") == "24 900 ₽"
            assert all(ru != en for ru, en in zip(labs.all_text_contents(), original))
            assert page.get_by_role("checkbox", name="Показать описания").is_checked()
            assert descriptions.evaluate_all(
                "els => els.every(el => el.textContent === el.dataset.ru && el.dataset.ru !== el.dataset.en)"
            )
        assert visible.count() == len(links)
        assert archive.get_attribute("open") is not None
        assert page.locator("#experiments a:visible").count() == len(links)
        assert (
            labs.evaluate_all("els => els.map(el => new URL(el.href).pathname)")
            == links
        )
        assert str(len(links) - 1) in archive.locator("summary").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert share.inner_text().strip() == (
            "Поделиться в X" if lang == "ru" else "Share on X"
        )
        assert share.get_attribute("href") == intent
        assert share.locator("svg").is_visible()
        for initial, amounts in (("yes", [100, 50, 50]), ("no", [50, 0, 50])):
            page.click(f"#before [data-val={initial}]")
            for strategy, n in zip(("retry", "assume", "check"), amounts):
                page.click(f"#after [data-val={strategy}]")
                assert page.inner_text("#amount") == "€" + str(n)
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), (width, lang)
    page.fill("[name=email]", "test@example.org")
    page.click("#lang")
    assert labs.all_text_contents() == original
    assert descriptions.all_text_contents() == english
    toggle.uncheck()
    assert visible.count() == 0
    archive.locator("summary").press("Space")
    assert page.locator("#experiments a:visible").count() == 1
    page.click("#resources summary")
    assert page.locator("#resources a[download]:visible").count() == 5
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    for key, value in dict(
        intent="sample", timeline="month", workflow="order", failure="restart"
    ).items():
        page.select_option(f"[name={key}]", value)
    page.click("#request button")
    assert not requests
    page.check("[name=consent]")
    page.click("#request button")
    page.wait_for_selector("#status.error", timeout=4000)
    page.click("#request button")
    page.wait_for_selector("#request", state="hidden", timeout=4000)
    assert requests[0] == requests[1]
    assert (
        requests[0]["email"] == "test@example.org"
        and requests[0]["source"] == "hf_blog"
    )
    assert all(
        set(e) == {"lang", "source", "content", "campaign", "event"} for e in events
    )
    assert {
        "visit",
        "demo_view",
        "demo_play",
        "demo_both",
        "demo_check",
        "offer_view",
        "form_start",
    } <= {e["event"] for e in events}, events
    assert not errors, errors
    page.set_default_timeout(3500)
    page.click('#sample a[href*="recovery-report.html"]')
    assert "2/5" in page.inner_text("h1")
    for key, count in (("failed", 3), ("loss", 2), ("drift", 1)):
        page.click(f'[data-filter="{key}"]')
        assert page.locator("details:visible").count() == count
    page.click('.bar a[href="#restart-paid"]')
    assert page.locator("#restart-paid[open]:visible").count() == 1
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    page.goto(base + "/recovery/index.html")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    for label, count in (("Cloud", 4), ("Local", 6), ("All", 10)):
        page.get_by_role("button", name=label, exact=True).click()
        assert page.locator("tbody tr:visible").count() == count
    assert page.locator("tbody td a").count() == 50
    page.locator("tbody td a").first.click()
    page.wait_for_selector("#restart-paid[open]")
    assert not errors, errors
    page.close()
    print(width, "passed")


if __name__ == "__main__":
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        docs = Path(temp) / "assets"
        build(source, docs)
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width in (1360, 860, 760, 375, 320):
            check(browser, width, docs)
        browser.close()
