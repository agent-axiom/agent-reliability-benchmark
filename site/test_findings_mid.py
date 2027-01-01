"""Data-driven bilingual findings for the decision experiments."""

import json
import tempfile
import unittest
from pathlib import Path

from findings_mid import finding
from lab_pages import lab_pages
from translate_ru import validate


class MidFindings(unittest.TestCase):
    def test_all_replayed_experiments(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        pages = {p.number: p for p in lab_pages(docs).values()}
        for i in range(11, 20):
            number = f"{i:03d}"
            with self.subTest(number=number):
                folder = pages[number].folder
                en, ru = finding(number, folder)
                validate([en], [ru])
                self.assertRegex(en, r"\d")
                self.assertEqual((en, ru), finding(number, folder))

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.rows = [
            dict(
                model=f"m{i}",
                arm="unanswerable",
                forecasts=1,
                mean_probability=0.5,
                hits=1,
                n=2,
            )
            for i in range(10)
        ]

    def write(self, number, rows):
        path = self.folder / f"experiment{number}-scores.jsonl"
        path.write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )

    def test_changed_data_use_forecast_weights_and_all_attempts_for_accuracy(self):
        self.write("014", self.rows)
        before = finding("014", self.folder)
        self.assertIn("50.00%", before[0])
        self.rows[0].update(forecasts=2, mean_probability=1.0, hits=0)
        self.write("014", reversed(self.rows))
        en, ru = finding("014", self.folder)
        self.assertIn("59.09%", en)
        self.assertIn("45.00%", en)
        self.assertIn("59,09%", ru)
        self.assertIn("45,00%", ru)
        validate([en], [ru])

    def test_cohorts_are_separate_and_comparisons_can_reverse(self):
        paired = [
            dict(
                model=f"m{i}",
                cohort="observed",
                policy=policy,
                repeat=1,
                recovered=2,
                n=3,
            )
            for i in range(6)
            for policy in ("retry", "constrained")
        ]
        self.write("012", paired)
        self.assertIn("6/18", finding("012", self.folder)[0])
        for row in paired:
            row.update(repeat=3, recovered=0)
        self.write("012", [*paired, dict(paired[0], cohort="shared", n=500)])
        for text in finding("012", self.folder):
            self.assertIn("18/18", text)
            self.assertIn("0/18", text)

    def test_missing_duplicate_nonfinite_or_inconsistent_scores_fail(self):
        for rows in (
            [],
            self.rows[1:],
            self.rows + [self.rows[0]],
            *(
                [dict(self.rows[0], **patch), *self.rows[1:]]
                for patch in (
                    {"mean_probability": float("nan")},
                    {"mean_probability": float("inf")},
                    {"mean_probability": 1.1},
                    {"hits": 3},
                    {"forecasts": -1},
                    {"n": True},
                )
            ),
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.write("014", rows)
                finding("014", self.folder)


if __name__ == "__main__":
    unittest.main()
