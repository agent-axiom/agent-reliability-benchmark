"""Only replay evidence with unambiguous semantics may produce a finding."""

import json
import tempfile
import unittest
from pathlib import Path

from replay_finding import finding


class ReplayFinding(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.explicit = "experiment029-finding.json"
        self.scores = "experiment029-scores.jsonl"
        self.source = "experiment029.jsonl"

    def write(self, name, *rows):
        (self.folder / name).write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )

    def test_generated_finding_wins_and_normalizes_like_the_page(self):
        self.write(
            self.explicit, {"en": "  Cafe\u0301   won 3.", "ru": "Кафе выиграло 3."}
        )
        self.write(self.source, {"correct": True})
        self.assertEqual(
            finding("029", self.folder, {self.explicit}),
            ("Café won 3.", "Кафе выиграло 3."),
        )
        self.assertIn("1 of 1", finding("029", self.folder, set())[0])

    def test_missing_translation_requires_a_valid_translator(self):
        self.write(self.explicit, {"en": "Passed 3."})
        for translator in (None, lambda parts: ["Пройдено 2."]):
            with self.assertRaises(ValueError):
                finding("029", self.folder, {self.explicit}, translator)
        self.assertEqual(
            finding("029", self.folder, {self.explicit}, lambda parts: ["Пройдено 3."]),
            ("Passed 3.", "Пройдено 3."),
        )

    def test_invalid_generated_copy_never_falls_back_to_raw_counts(self):
        self.write(self.source, {"correct": True})
        for bad in (
            "",
            "  ",
            None,
            "<b>1</b>",
            "1\ncall",
            "1 @me",
            "1 www.x.dev",
            "1 https://x.dev",
            "A\u2028B 1",
            "1\x00",
        ):
            self.write(self.explicit, {"en": bad, "ru": "Верно 1."})
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                finding("029", self.folder, {self.explicit})
        for bad in ([], {"ru": "Тест"}, {"en": "1", "ru": "Верно 2."}):
            self.write(self.explicit, bad)
            with self.assertRaises(ValueError):
                finding("029", self.folder, {self.explicit})

    def test_real_scores_exclude_pilots_and_prior_counts(self):
        folder = Path(__file__).resolve().parents[1] / "docs/lab/prior"
        en, ru = finding("028", folder, {"experiment028-scores.jsonl"})
        rows = [
            json.loads(line)
            for line in (folder / "experiment028-scores.jsonl").read_text().splitlines()
        ]
        hits = [row["hits"] for row in rows if row["role"] == "candidate"]
        count = "–".join(map(str, sorted({min(hits), max(hits)})))
        self.assertIn(f"{count} of 512", en)
        self.assertIn(f"{count} из 512", ru)

    def test_scores_require_comparable_distinct_models(self):
        row = {"model": "a", "hits": 3, "calls": 4}
        self.write(self.scores, row)
        self.assertIn("3 of 4", finding("029", self.folder, {self.scores})[0])
        for other in (
            row,
            dict(row, model="b", calls=5),
            dict(row, role="candidate"),
            dict(row, model="b", hits=True),
            dict(row, model="b", hits=5),
            {"f1": 1},
        ):
            self.write(self.scores, row, other)
            with self.subTest(other=other):
                self.assertIsNone(finding("029", self.folder, {self.scores}))

    def test_boolean_counts_require_a_single_metric_and_group(self):
        self.write(self.source, {"passed": False}, {"passed": True})
        self.assertIn("1 of 2", finding("029", self.folder, set())[0])
        for other in (
            {"passed": 1},
            {"correct": True},
            {"passed": True, "arm": "x"},
            {"passed": True, "model": "m"},
            {"f1": 1},
        ):
            self.write(self.source, {"passed": False}, other)
            with self.subTest(other=other):
                self.assertIsNone(finding("029", self.folder, set()))


if __name__ == "__main__":
    unittest.main()
