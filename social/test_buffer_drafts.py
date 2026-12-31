import unittest
from unittest.mock import Mock, patch

import buffer_drafts as d
import buffer_queue as b

URL = "https://reliability.kosarevsky.dev/lab/sample/"
HEADLINE = "Can models recover?"
SUMMARY = "Replay the same test on 128 fixes."
PAGE = (f'<meta name="description" content="{SUMMARY}">'
        '<h1>Can <span>models<br>recover?</span></h1>')
FINDING = "Only 9 switches helped & 12 tied."
TEXT = f"{HEADLINE}\n\n{FINDING}\n\n{URL}"
POSTS = {"029": (TEXT, URL)}


class ComposeTests(unittest.TestCase):
    def test_nested_markup_and_entities(self):
        html = PAGE + '<p id="finding">\n  Only&nbsp;9 <b>switches</b> helped &amp; 12 tied.\n</p>'
        self.assertEqual(d.compose(html, URL), TEXT)

    def test_fallback_uses_the_entire_description(self):
        for finding in (None, "Test. " * 60 + "Only 2 won.", "Ask @someone.",
                        "See https://example.org/ for results."):
            with self.subTest(finding=finding):
                html = PAGE if finding is None else PAGE + f'<p id="finding">{finding}</p>'
                self.assertEqual(d.compose(html, URL), f"{HEADLINE}\n\n{SUMMARY}\n\n{URL}")

    def test_reject_lookalike_domain(self):
        with self.assertRaises(d.Stop):
            d.compose(PAGE, URL.replace(".dev/", ".dev.example.com/"))


def success(**changes):
    post = {"id": "draft1", "channelId": "abc", "text": TEXT, "status": "draft", **changes}
    return {"createPost": {"__typename": "PostActionSuccess", "post": post}}


class DraftMutationTests(unittest.TestCase):
    def test_only_create_a_draft(self):
        api = Mock(return_value=success())
        d.save_draft(api, "abc", TEXT)
        api.assert_called_once_with(d.CREATE_DRAFT, {"id": "abc", "text": TEXT})
        self.assertIn("saveToDraft: true", d.CREATE_DRAFT)
        self.assertIn("needsApproval: false", d.CREATE_DRAFT)
        self.assertNotRegex(d.CREATE_DRAFT, r"\bdueAt\s*:")

    def test_reject_unconfirmed_drafts(self):
        wrong_type = success()
        wrong_type["createPost"]["__typename"] = "MutationError"
        for result in (wrong_type, success(id=""), success(channelId="other"),
                       success(text="changed"), success(status="scheduled")):
            with self.subTest(result=result):
                api = Mock(return_value=result)
                with self.assertRaises(d.Stop):
                    d.save_draft(api, "abc", TEXT)
                api.assert_called_once()

    def test_no_retry_after_timeout(self):
        api = Mock(side_effect=TimeoutError)
        with self.assertRaises((TimeoutError, d.Stop)):
            d.save_draft(api, "abc", TEXT)
        api.assert_called_once()


@patch("builtins.print", lambda *args: None)
class DraftProcessTests(unittest.TestCase):
    def setUp(self):
        self.items = []
        self.writes = []
        self.channel = {
            "id": "abc", "organizationId": "org", "name": "ExampleLab", "service": "twitter",
            "isLocked": False, "isDisconnected": False, "isQueuePaused": False,
            "timezone": "Europe/Moscow",
            "postingSchedule": [dict(day=day, paused=False, times=["19:00"]) for day in ("tue", "thu")],
        }

    def api(self, query, variables):
        if query == b.TARGET:
            return {"channel": self.channel}
        if query == b.HISTORY:
            return {"posts": {"edges": [{"node": item} for item in self.items],
                              "pageInfo": {"hasNextPage": False, "endCursor": None}}}
        self.assertEqual(query, d.CREATE_DRAFT)
        self.writes.append(variables)
        return success()

    def test_empty_batch_skips_api(self):
        api = Mock()
        d.process(api, "abc", "ExampleLab", {})
        api.assert_not_called()

    def test_draft_even_with_ten_scheduled_posts(self):
        self.items = [dict(id=str(i), channelId="abc", text=f"Other {i}", status="scheduled")
                      for i in range(10)]
        d.process(self.api, "abc", "ExampleLab", POSTS)
        self.assertEqual(self.writes, [{"id": "abc", "text": TEXT}])

    def test_same_lab_link_blocks_duplicate_in_every_status(self):
        for status in ("draft", "needs_approval", "scheduled", "sending", "sent", "error"):
            with self.subTest(status=status):
                self.items = [dict(id="1", channelId="abc", text="Changed copy\n" + URL, status=status)]
                d.process(self.api, "abc", "ExampleLab", POSTS)
                self.assertEqual(self.writes, [])

    def test_reject_other_channel(self):
        with self.assertRaises(d.Stop):
            d.process(self.api, "abc", "Other", POSTS)
        self.assertEqual(self.writes, [])


class ReleaseTests(unittest.TestCase):
    def lab(self, number):
        return (f"<title>Lab - Agent Anvil {number}</title>"
                f'<div class="tag">AGENT ANVIL / EXPERIMENT {number}</div>'
                + PAGE + f'<p id="finding">{FINDING}</p>')

    def test_no_backfill_and_no_subpages(self):
        paths = (b"docs/lab/archive/index.html\0docs/lab/sample/index.html\0"
                 b"docs/lab/other/docs/index.html\0docs/lab/sample/graph.js\0")
        pages = [paths, self.lab("028").encode(), self.lab("029").encode()]
        with patch("buffer_drafts.subprocess.check_output", side_effect=pages):
            self.assertEqual(d.releases("HEAD"), {"029": (self.lab("029"), URL)})

    def test_conflicting_numbers_stop_the_scan(self):
        pages = [b"docs/lab/sample/index.html\0",
                 self.lab("029").replace("EXPERIMENT 029", "EXPERIMENT 030").encode()]
        with patch("buffer_drafts.subprocess.check_output", side_effect=pages), self.assertRaises(d.Stop):
            d.releases("HEAD")

    def test_only_new_numbers_in_batch(self):
        old = {"029": (self.lab("029"), URL)}
        current = {**old, "030": (self.lab("030"), d.LAB + "next/"),
                   "031": (self.lab("031"), d.LAB + "more/")}
        with patch("buffer_drafts.ensure_live", side_effect=lambda url, n: self.lab(n)) as live:
            self.assertEqual(list(d.prepare(current, old)), ["030", "031"])
            self.assertEqual(live.call_count, 2)
            self.assertEqual(d.prepare(current, current), {})
            self.assertEqual(live.call_count, 2)

    def test_require_live_copy_to_match_main(self):
        page = self.lab("029")
        with patch("buffer_drafts.ensure_live", return_value=page.replace("Only 9", "Only 7")):
            with self.assertRaises(d.Stop):
                d.prepare({"029": (page, URL)}, {})
        with patch("buffer_drafts.ensure_live", return_value=page):
            self.assertEqual(d.prepare({"029": (page, URL)}, {}), POSTS)
