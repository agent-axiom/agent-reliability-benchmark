"""Optional browser tests against a built site, including offline fixtures."""

import os
import unittest
from .protocol import ROOT
from .cohort import COHORT

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "Optional Playwright smoke test")
@unittest.skipUnless(
    os.getenv("BENCH_SITE") or (ROOT / "cloud/results.jsonl").exists(),
    "No hosted data yet",
)
class CloudBoard(unittest.TestCase):
    def test_cloud(self):
        url = os.getenv("BENCH_SITE", (ROOT / "docs/index.html").as_uri())
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH")
            )
            for width in (1360, 860, 760, 375, 320):
                p = browser.new_page(
                    viewport={"width": width, "height": 940},
                    locale="en-US",
                    extra_http_headers={"DNT": "1"},
                )
                errors = []
                p.on("pageerror", lambda error: errors.append(str(error)))
                p.goto(url + "?lang=ru#board")
                self.assertFalse(errors)
                self.assertEqual(p.locator("#ranks button").count(), len(COHORT))
                self.assertEqual(p.locator("#matrix button").count(), 120)
                p.select_option("#backend", "both")
                for panel, n in [("paired", 30), ("full", 150), ("new", 120)]:
                    p.select_option("#panel", panel)
                    self.assertEqual(
                        p.locator("#ranks button").count(), 6 + len(COHORT)
                    )
                    self.assertEqual(p.locator("#matrix button").count(), n)
                    self.assertTrue(
                        p.evaluate("document.documentElement.scrollWidth<=innerWidth"),
                        width,
                    )
                for sort in ("risk", "latency", "price", "pass"):
                    p.select_option("#order", sort)
                    p.locator("#ranks button").first.click()
                    p.locator("#matrix button").last.click()
                    self.assertIn("N120", p.inner_text("#trace"))
                p.click("#lang")
                prev = p.inner_text("#trace")
                p.reload()
                self.assertEqual(prev, p.inner_text("#trace"))
                p.click("#new")
                self.assertEqual(p.locator("#totals b").first.inner_text(), "135 / 720")
                p.click("#compareVersions")
                self.assertEqual(p.locator("#totals b").nth(1).inner_text(), "34 / 180")
                p.click("#legacy")
                self.assertEqual(p.locator("#totals b").first.inner_text(), "16 / 180")
                p.click("#cloud")
                self.assertEqual(p.locator("#ranks button").count(), 6 + len(COHORT))
                self.assertFalse(errors)
                p.close()
            browser.close()
