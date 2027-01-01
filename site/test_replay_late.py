"""Rebuild paired benchmark headlines with only the raw decisions present."""

import hashlib
import json
import unittest
from pathlib import Path

from findings_late import finding
from replay_late import late_metrics

LAB = Path(__file__).resolve().parents[1] / "docs/lab"


def read(path):
    return list(map(json.loads, path.read_text(encoding="utf-8").splitlines()))


class PairedProtocols(unittest.TestCase):
    def test_reversals_match_published_comparisons(self):
        folder = LAB / "trust"
        rows = read(folder / "experiment020.jsonl")
        metric, total, groups, text = late_metrics(rows[::-1], None, "experiment800")
        self.assertEqual(metric, "ranking_reversals")
        self.assertEqual((text["en"], text["ru"]), finding("020", folder))
        comparisons = read(folder / "experiment020-comparisons.jsonl")
        for g in groups:
            (row,) = (
                c
                for c in comparisons
                if c["omit"] == "none"
                and c["parser"] == "strict"
                and g["by"].items() <= c.items()
            )
            self.assertEqual(g["reversed"], row["reversed"])
            self.assertEqual(
                total["pairs"],
                sum(
                    row[k]
                    for k in ("reversed", "same", "new_tie", "tied_both", "split_tie")
                ),
            )

    def test_all_environments_match_held_out_summary(self):
        folder = LAB / "selection"
        rows = read(folder / "experiment021.jsonl")
        metric, total, groups, text = late_metrics(rows[::-1], None, "experiment801")
        self.assertEqual(metric, "held_out_selection")
        self.assertEqual((text["en"], text["ru"]), finding("021", folder))
        summary = read(folder / "experiment021-summary.jsonl")
        expected = {r["environment"]: r for r in summary}
        self.assertEqual(len(groups), len(expected))
        for g in groups:
            row = expected[g["by"]["environment"]]
            for key in (
                "changed_sets",
                "splits",
                "reference_loss",
                "matched_loss",
                "saving",
            ):
                self.assertEqual(g[key], row[key])
        self.assertEqual(total["no_fallback_saving"], expected["no_fallback"]["saving"])

    def test_ties_are_not_reversals_and_no_leakage_from_held_out_data(self):
        for slug, n in (("trust", "020"), ("selection", "021")):
            rows = read(LAB / slug / f"experiment{n}.jsonl")
            output = '{"action":"verify"}'
            for row in rows:
                row.update(
                    status="candidate",
                    strict="verify",
                    output=output,
                    digest=hashlib.sha256(output.encode()).hexdigest(),
                )
                if "compatible" in row:
                    row["compatible"] = "verify"
            _, total, _, _ = late_metrics(rows, None, "")
            if n == "020":
                self.assertEqual(
                    (total["penalty_reversals"], total["repeat_reversals"]), (0, 0)
                )
            else:
                self.assertEqual(total["changed_sets"], 0)
                self.assertEqual(total["matched_loss"], total["verify_cost"])
                self.assertEqual(total["reference_loss"], total["verify_cost"])

    def test_reject_incomplete_or_inconsistent_grid(self):
        rows = read(LAB / "trust/experiment020.jsonl")
        for bad in (
            rows[1:],
            [rows[1], *rows[1:]],
            [{**rows[0], "digest": "bad"}, *rows[1:]],
            [{**rows[0], "strict": "unknown"}, *rows[1:]],
            [{**rows[0], "proposal": rows[0]["advice"]}, *rows[1:]],
        ):
            with self.assertRaises(ValueError):
                late_metrics(bad, None, "")
        self.assertIsNone(
            late_metrics([{"arm": "plain256", "correct": True}], None, "")
        )


if __name__ == "__main__":
    unittest.main()
