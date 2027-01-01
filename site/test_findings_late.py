"""The 020–028 headline calculations must track replay data, including reversals."""

import json
import tempfile
import unittest
from pathlib import Path

from findings_late import finding
from lab_pages import lab_pages
from translate_ru import validate


class LateFindings(unittest.TestCase):
    def test_published_aggregates_and_matching_numbers(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        pages = {p.number: p for p in lab_pages(docs).values()}
        for i in range(20, 29):
            n = f"{i:03}"
            with self.subTest(number=n):
                en, ru = finding(n, pages[n].folder)
                validate([en], [ru])
                self.assertIn("%" if i > 21 else " of ", en)
                self.assertNotIn("None", en + ru)

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.folder / "experiment028-results.jsonl"
        self.prior = {
            "candidates": ["gpt-6-luna", "gpt-6.2-sol", "glm-5.3-flash", "glm-5.3"],
            "policy": "prior",
            "size": 20,
            "splits": 120,
            "accuracy": 0.7,
        }
        self.weighted = dict(
            self.prior, policy="weighted", accuracy=0.685, better=1, worse=10, flat=0
        )

    def write(self, *rows):
        self.path.write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
        )

    def test_more_switches_can_help_and_weighted_can_win(self):
        self.write(self.prior, self.weighted)
        en, ru = finding("028", self.folder)
        self.assertIn("68.50%", en)
        self.assertIn("11 из 120", ru)
        new = dict(self.weighted, better=20, worse=2, accuracy=0.78)
        self.write(new, dict(new, size=16), self.prior)
        en, ru = finding("028", self.folder)
        self.assertIn("78.00%", en)
        self.assertIn("22 of 120", en)
        self.assertIn("78,00%", ru)
        self.assertIn("22 из 120", ru)
        self.assertNotIn("68.50%", en)

    def test_reject_missing_ambiguous_or_invalid_results(self):
        for rows in (
            [],
            [self.prior],
            [self.prior, self.weighted, self.weighted],
            [self.prior, dict(self.weighted, splits=0)],
            [self.prior, dict(self.weighted, better=111)],
            [self.prior, dict(self.weighted, better=True)],
            [self.prior, dict(self.weighted, accuracy=1.1)],
            [self.prior, dict(self.weighted, accuracy=float("nan"))],
            [self.prior, dict(self.weighted, accuracy=float("inf"))],
        ):
            self.write(*rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                finding("028", self.folder)

    def test_primary_comparison_is_not_affected_by_an_omission(self):
        self.path = self.folder / "experiment020-comparisons.jsonl"
        row = dict(
            omit="none",
            arm="plain256",
            parser="strict",
            penalty=40,
            reversed=5,
            same=2,
            new_tie=1,
            split_tie=1,
            tied_both=1,
        )
        repeat = dict(row, arm="repeat", penalty=8, reversed=0, same=7)
        self.write(dict(row, omit="T16", reversed=3, same=4), row, repeat)
        en, ru = finding("020", self.folder)
        self.assertIn("5 of 10", en)
        self.assertIn("0 из 10", ru)
        self.write(dict(row, same=1), repeat)
        with self.assertRaises(ValueError):
            finding("020", self.folder)


if __name__ == "__main__":
    unittest.main()
