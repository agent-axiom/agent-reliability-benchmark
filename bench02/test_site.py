"""Exercise the public comparison UI with an optional Playwright installation."""

import os
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "Optional Playwright smoke test")
class Leaderboard(unittest.TestCase):
    def test_filters_and_deep_links(self):
        index = Path(__file__).resolve().parents[1] / "docs" / "index.html"
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH")
            )
            for width in (375, 1360):
                page = browser.new_page(viewport=dict(width=width, height=920))
                page.goto(index.as_uri() + "?view=new&lang=en#board")
                totals = page.locator("#totals b")
                grid = page.locator("#matrix button")
                self.assertEqual(totals.first.inner_text(), "135 / 720")
                self.assertEqual(grid.count(), 120)
                page.check("#closing")
                self.assertIn(
                    "gpt-oss", page.locator("#ranks button").first.inner_text()
                )
                page.uncheck("#closing")
                for level, count in [("easy", 64), ("medium", 51), ("hard", 20)]:
                    page.click("#" + level)
                    self.assertEqual(totals.first.inner_text(), f"{count} / 240")
                    self.assertEqual(grid.count(), 40)
                page.click("#compareVersions")
                page.click("#lang")
                for mode, count in [("menu", 16), ("raw", 0), ("structured", 1)]:
                    page.click("#" + mode)
                    self.assertEqual(totals.first.inner_text(), f"{count} / 180")
                    self.assertEqual(totals.nth(1).inner_text(), "34 / 180")
                    self.assertEqual(grid.count(), 30)
                    self.assertEqual(page.locator("#trace>div").count(), 4)
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth<=innerWidth"
                        )
                    )
                grid.last.click()
                trace = page.inner_text("#trace")
                page.reload()
                self.assertEqual(page.inner_text("#trace"), trace)
                page.goto(index.as_uri() + "?mode=structured#board")
                self.assertEqual(totals.first.inner_text(), "1 / 180")
                page.close()
            browser.close()
