import json
import unittest
from evaluate import screen, clean, sha
from report import classify, build, OUT, HERE, read


class Protocol(unittest.TestCase):
    def test_filter(self):
        self.assertEqual(
            screen(clean("```python\ndef test_regression(): assert x\n```")), "ready"
        )
        for text, result in (
            ("def test_regression(): pass", "assertion"),
            ("def test_regression(:", "syntax"),
            ("import os\ndef test_regression(): assert os", "policy"),
            ("def test_other(): assert 2", "shape"),
            ("", "empty"),
        ):
            self.assertEqual(screen(text), result)

    def test_differential(self):
        src = "def test_regression(): assert result"
        r = dict(
            model="m",
            id="B01",
            source=src,
            digest=sha(src),
            screen="ready",
            accepted=True,
        )
        pair = ["pass", "fail"]
        for pairs, result in (
            ([pair] * 5, "confirmed"),
            ([["pass", "pass"]], "both pass"),
            ([["pass", "error"]], "parent error"),
            ([["timeout", "fail"]], "fixed failed"),
            ([pair, ["pass", "skip"]], "unstable"),
        ):
            self.assertEqual(classify(dict(r, pairs=pairs)), result)
        with self.assertRaises(ValueError):
            classify(dict(r, pairs=[pair]))
        self.assertEqual(
            classify(dict(r, pairs=[pair] * 5, accepted=False)), "reviewed out"
        )

    def test_release(self):
        rows = read(OUT / "experiment006.jsonl")
        stats = build(rows)
        self.assertEqual(len(stats), 10)
        reviews = json.loads((HERE / "reviews.json").read_text())
        self.assertEqual(sum(s["stable"] for s in stats), len(reviews))
        with self.assertRaises(ValueError):
            build(rows[:-1] + rows[:1])
        for s in stats:
            self.assertLessEqual(s["confirmed"], s["stable"])
