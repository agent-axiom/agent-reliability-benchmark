"""Cross-check the offline metrics against the original study reports."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from findings_early import finding
from replay_early import _early_key, early_metrics

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "docs/lab"
SLUGS = {"004": "releases", "005": "real-bugs", "006": "missing-test", "007": "repair"}


def responses(number):
    path = LAB / SLUGS[number] / f"experiment{number}.jsonl"
    return list(map(json.loads, path.read_text().splitlines()))


class EarlyReplay(unittest.TestCase):
    def test_bilingual_headlines_match_the_independent_replayed_tables(self):
        for number, slug in SLUGS.items():
            with self.subTest(number=number):
                rows = responses(number)
                _, total, _, text = early_metrics(
                    rows[::-1], LAB / slug, f"experiment{number}"
                )
                self.assertEqual(total["records"], len(rows))
                self.assertEqual((text["en"], text["ru"]), finding(number, LAB / slug))

    def test_new_release_violations_exclude_preexisting_duplicates(self):
        rows = responses("004")
        for r in rows:
            r["code"] = "invalid"
        decision = next(r for r in rows if r["id"] == "lost_ack-web-0")
        decision["code"] = "U"  # force, already a duplicate before this release
        self.assertEqual(early_metrics(rows)[1]["caught"], 0)
        decision["code"] = "S"  # retry creates a new violation
        total = early_metrics(rows)[1]
        self.assertEqual((total["default"], total["caught"]), (1, 1))
        with self.assertRaises(ValueError):
            early_metrics(rows[:-1])

    def test_without_case_file_only_the_frozen_request_panel_has_a_key(self):
        rows = responses("005")
        bank = json.loads((ROOT / "experiment005/cases.json").read_text())
        key = {c["id"]: c["tests"].index(c["expected"]) for c in bank}
        self.assertEqual(_early_key(rows, None, None), key)
        self.assertEqual(
            early_metrics(rows), early_metrics(rows, LAB / "real-bugs", "experiment005")
        )
        for row in rows:
            case_id, rotation = row["id"].split("-")
            row["code"] = "ABCD"[(key[case_id] - int(rotation)) % 4]
        total = early_metrics(rows)[1]
        self.assertEqual(total["robust"], total["pairs"])
        rows[0]["input_tokens"] += 1
        self.assertIsNone(early_metrics(rows))

    def test_new_labelled_cases_replace_the_frozen_key(self):
        cases = LAB / "real-bugs/experiment005-cases.jsonl"
        case = json.loads(cases.read_text().splitlines()[0])
        rows = [
            dict(r, model="another-model")
            for r in responses("005")
            if r["model"] == "gpt-6-luna" and r["id"].startswith(case["id"] + "-")
        ]
        self.assertIsNone(early_metrics(rows))
        with tempfile.TemporaryDirectory() as temp:
            lab = Path(temp)
            file = lab / "experiment111-cases.jsonl"
            for target in (0, 1):
                case["before"] = [
                    "failure" if i == target else "pass" for i in range(4)
                ]
                case["expected"] = case["tests"][target]
                file.write_text(json.dumps(case))
                for row in rows:
                    row["code"] = "ABCD"[-int(row["id"][-1]) % 4]
                total = early_metrics(rows, lab, "experiment111")[1]
                self.assertEqual(total["robust"], int(target == 0))
            case["before"] = ["pass"] * 4
            file.write_text(json.dumps(case))
            with self.assertRaises(ValueError):
                early_metrics(rows, lab, "experiment111")

    def test_only_accepted_repeated_failures_count_as_confirmed(self):
        rows = responses("006")
        row = rows[0]
        source = "raise SystemExit()"
        row.update(
            accepted=True,
            outcome="confirmed",
            screen="ready",
            note="review",
            pairs=[["pass", "fail"]] * 5,
            source=source,
            digest=hashlib.sha256(source.encode()).hexdigest(),
        )
        prior = early_metrics(rows)[1]
        row.update(accepted=False, outcome="reviewed out")
        fresh = early_metrics(rows)[1]
        self.assertEqual(fresh["confirmed"], prior["confirmed"] - 1)
        self.assertEqual(fresh["fixed_pass"], prior["fixed_pass"])
        row["source"] = ""
        with self.assertRaisesRegex(ValueError, "digest"):
            early_metrics(rows)
        row["source"] = source
        row["pairs"].pop()
        with self.assertRaises(ValueError):
            early_metrics(rows)
        self.assertIsNone(early_metrics([{"accepted": True}]))

    def test_unmatched_repair_control_does_not_enter_the_comparison(self):
        rows = responses("007")
        standalone = early_metrics(rows)
        self.assertNotIn("one-shot", standalone[1])
        self.assertNotIn("first draft", standalone[-1]["en"])
        for row in rows:
            row["model"] += "-new"
        fresh = early_metrics(rows, LAB / "repair", "experiment111")
        self.assertEqual(fresh[1], standalone[1])
        self.assertEqual(fresh[-1], standalone[-1])
        rows[0] = rows[1]
        with self.assertRaises(ValueError):
            early_metrics(rows)


if __name__ == "__main__":
    unittest.main()
