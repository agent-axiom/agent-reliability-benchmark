"""The default replay summarizes observations without inferring a scoring rule."""

import json
import unittest
from pathlib import Path

from replay_registry import default_method
from replay_template import finding, summarize
from translate_ru import validate


class DefaultReplay(unittest.TestCase):
    def test_flags_and_aggregate_counts(self):
        for key in ("hit", "correct", "passed"):
            with self.subTest(key=key):
                rows = [{key: True}, {key: False}]
                summary = summarize(rows)
                self.assertEqual(summary["metric"], key)
                self.assertEqual(summary["total"], {"true": 1, "records": 2})
                self.assertEqual(summary["groups"], [])
                text = finding(summary, rows)
                self.assertIn("1 of 2", text["en"])
                validate([text["en"]], [text["ru"]])
        rows = [{"hits": 2, "calls": 4}, {"hits": 0, "calls": 3}]
        summary = summarize(rows)
        self.assertEqual(summary["total"], {"hits": 2, "calls": 7, "records": 2})
        text = finding(summary, rows)
        self.assertIn("2 hits", text["en"])
        self.assertIn("7 calls", text["en"])
        validate([text["en"]], [text["ru"]])

    def test_no_metric_for_ambiguous_data(self):
        for rows in (
            [{"correct": 1}],
            [{"passed": ["test_a", "test_b"]}],
            [{"correct": True}, {"hit": False}],
            [{"hit": True}, {"model": "a"}],
            [{"correct": True, "passed": False}],
            [{"hits": 1, "calls": 0}],
            [{"hits": True, "calls": 2}],
            [{"hits": -1, "calls": 3}],
            [{"hits": 5, "calls": 3}],
            [{"answer": "A", "expected": "A"}],
        ):
            with self.subTest(rows=rows):
                summary = summarize(rows)
                self.assertIsNone(summary["metric"])
                self.assertIsNone(finding(summary, rows))

    def test_real_responses_reconcile_by_model_and_arm(self):
        lab = Path(__file__).resolve().parents[1] / "docs/lab/prior"
        raw = lab / "experiment028.jsonl"
        rows = [json.loads(line) for line in raw.read_text().splitlines()]
        result = summarize(rows)
        scores = lab / "experiment028-scores.jsonl"
        for row in map(json.loads, scores.read_text().splitlines()):
            groups = [g for g in result["groups"] if g["by"]["model"] == row["model"]]
            self.assertEqual(sum(g["records"] for g in groups), row["calls"])
            self.assertEqual(sum(g["true"] for g in groups), row["hits"])
            self.assertEqual(
                {g["by"]["arm"] for g in groups},
                {r["arm"] for r in rows if r["model"] == row["model"]},
            )

    def test_only_a_safe_relative_lab_name_can_enter_the_template(self):
        for name in ('docs/lab/unsafe"', "docs/lab/../private", "/tmp/lab"):
            with self.assertRaises(ValueError):
                default_method(Path(name))


if __name__ == "__main__":
    unittest.main()
