import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import buffer_queue as b

URL = "https://reliability.kosarevsky.dev/lab/foo-bar/"
TEXT = "Which model would you pick?\n\nReplay experiment 029.\n" + URL


class ApprovedPostTests(unittest.TestCase):
    @patch("buffer_queue.build_opener")
    def test_require_the_page_number_not_a_citation(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.status = 200
        response.headers.get_content_type.return_value = "text/html"
        page = (b"<title>Test - Agent Anvil 029</title>"
                b'<div class="tag">AGENT ANVIL / EXPERIMENT 029</div>'
                b"<p>See also Experiment 028.</p>")
        response.read.return_value = page
        b.ensure_live(URL, "029")
        with self.assertRaises(b.Stop):
            b.ensure_live(URL, "028")
        response.read.return_value = page.replace(b"EXPERIMENT 029", b"EXPERIMENT 028")
        with self.assertRaises(b.Stop):
            b.ensure_live(URL, "029")

    def test_valid_post_and_length_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "029.txt"
            for text in (TEXT, "A" * (279 - len(URL)) + "\n" + URL):
                path.write_text(text + "\n", encoding="utf-8")
                self.assertEqual(b.read_post(path), (text, URL))

    def test_reject_unsafe_post(self):
        cases = [
            ("29.txt", TEXT), ("foo.txt", TEXT), ("029.txt", ""),
            ("029.txt", URL), ("029.txt", "Missing link"),
            ("029.txt", "A" * (280 - len(URL)) + "\n" + URL),
            ("029.txt", "@someone " + TEXT), ("029.txt", "€ " + TEXT),
            ("029.txt", "Hello\t" + TEXT), ("029.txt", TEXT + "\nAfter"),
            ("029.txt", "See " + URL), ("029.txt", "https://example.org/\n" + TEXT),
            ("029.txt", TEXT.replace(".dev/", ".dev.example.org/")),
            ("029.txt", TEXT.replace("/lab/", "/other/")),
        ]
        with tempfile.TemporaryDirectory() as folder:
            for name, text in cases:
                with self.subTest(name=name, text=text):
                    path = Path(folder) / name
                    path.write_text(text, encoding="utf-8")
                    with self.assertRaises(b.Stop):
                        b.read_post(path)


class BufferQueueTests(unittest.TestCase):
    def setUp(self):
        self.channel = {
            "id": "abc", "organizationId": "org", "name": "ExampleLab",
            "service": "twitter", "isLocked": False, "isQueuePaused": False,
            "isDisconnected": False, "timezone": "Europe/Moscow",
            "postingSchedule": [
                {"day": day, "paused": False, "times": ["19:00"]} for day in ("tue", "thu")
            ],
        }
        self.pages = [[]]
        self.cursors = []
        self.writes = []

    def api(self, query, variables):
        if "query Target" in query:
            return {"channel": self.channel}
        if "query History" in query:
            self.cursors.append(variables["after"])
            page = self.pages.pop(0)
            return {"posts": {
                "edges": [{"node": item} for item in page],
                "pageInfo": {"hasNextPage": bool(self.pages), "endCursor": "next" if self.pages else None},
            }}
        self.assertIn("mutation Add", query)
        self.writes.append(variables["input"])
        return {"createPost": {"__typename": "PostActionSuccess", "post": {
            "id": "123", "status": "scheduled", "channelId": "abc",
            "dueAt": "2027-02-02T16:00:00Z", "text": TEXT,
        }}}

    def enqueue(self, send=True):
        return b.enqueue(self.api, "abc", "ExampleLab", TEXT, URL, send=send)

    def test_dry_run(self):
        self.assertEqual(b.enqueue(self.api, "abc", "ExampleLab", TEXT, URL), "ready")
        self.assertEqual(self.cursors, [None])
        self.assertEqual(self.writes, [])

    @patch("builtins.print")
    def test_connection_check_cannot_post(self, output):
        with (patch.dict(b.os.environ, BUFFER_CHANNEL_ID="abc", BUFFER_HANDLE="ExampleLab"),
              patch.object(b, "buffer_api", self.api),
              patch.object(b.sys, "argv", ["buffer_queue.py", "check"]) as argv):
            b.main()
            output.assert_called_once_with("Verified X channel and schedule. Scheduled posts:", 0)
            self.assertEqual(self.cursors, [None])
            argv.append("--send")
            with self.assertRaises(b.Stop):
                b.main()
        self.assertEqual(self.writes, [])

    def test_no_retry_if_buffer_times_out(self):
        def timeout_on_write(query, variables):
            result = self.api(query, variables)
            if query == b.ADD:
                raise TimeoutError()
            return result

        with self.assertRaises(TimeoutError):
            b.enqueue(timeout_on_write, "abc", "ExampleLab", TEXT, URL, send=True)
        self.assertEqual(len(self.writes), 1)

    def test_unresolved_items_block_reposting(self):
        for status in ("draft", "needs_approval", "error"):
            with self.subTest(status=status):
                self.pages = [[dict(channelId="abc", status=status, text=TEXT)]]
                with self.assertRaises(b.Stop):
                    self.enqueue()
                self.assertEqual(self.writes, [])

    @patch("builtins.print")
    def test_add_once(self, output):
        self.assertEqual(self.enqueue(), "scheduled")
        output.assert_called_once_with("Scheduled for", "2027-02-02T16:00:00Z")
        self.assertEqual(len(self.writes), 1)
        expected = {"channelId": "abc", "text": TEXT, "mode": "addToQueue",
                    "schedulingType": "automatic", "aiAssisted": True}
        for key, value in expected.items():
            self.assertEqual(self.writes[0][key], value)

    def test_reject_channel_or_schedule_change(self):
        original = self.channel
        for key, value in [
            ("id", "xyz"), ("name", "Other"), ("service", "linkedin"),
            ("isQueuePaused", True), ("isLocked", True), ("isDisconnected", True),
            ("timezone", "UTC"), ("postingSchedule", original["postingSchedule"][:1]),
            ("postingSchedule", [dict(slot, times=["09:00"]) for slot in original["postingSchedule"]]),
        ]:
            with self.subTest(key=key, value=value):
                self.channel = {**original, key: value}
                self.pages = [[]]
                with self.assertRaises(b.Stop):
                    self.enqueue()
                self.assertEqual(self.writes, [])

    def test_duplicate_url_in_older_sent_post(self):
        self.pages = [
            [{"id": "2", "channelId": "abc", "text": "Newer post", "status": "sent"}],
            [{"id": "1", "channelId": "abc", "text": "Other wording\n" + URL, "status": "sent"}],
        ]
        self.assertEqual(self.enqueue(), "duplicate")
        self.assertEqual(self.cursors, [None, "next"])
        self.assertEqual(self.writes, [])

    def test_full_queue(self):
        self.pages = [[{"id": str(i), "channelId": "abc", "text": f"Other {i}", "status": "scheduled"}
                       for i in range(10)]]
        with self.assertRaises(b.Stop):
            self.enqueue()
        self.assertEqual(self.writes, [])
