"""Cross-check paired outcomes with the published score tables, not directory names."""

import json
import unittest
from pathlib import Path

import findings_early
import findings_mid
from replay_mid import mid_metrics
from translate_ru import validate


class PairedMetrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lab = Path(__file__).resolve().parents[1] / "docs/lab"
        cls.labs = {}
        for number in ("010", "011", "012", "013"):
            path = next(lab.rglob(f"experiment{number}.jsonl"))
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            cls.labs[number] = (path.parent, rows)

    def test_matches_author_headlines_without_using_scores_as_input(self):
        for number, (folder, rows) in self.labs.items():
            with self.subTest(number=number):
                _, total, groups, text = mid_metrics(rows, None, "experiment999")
                self.assertEqual(total["records"], len(rows))
                self.assertTrue(groups)
                validate([text["en"]], [text["ru"]])
                source = findings_early if number == "010" else findings_mid
                en, ru = source.finding(number, folder)
                if number == "012":
                    # The source experiment number is not part of the input data.
                    en = en.replace(
                        "blocks recorded in experiment 011",
                        "observed blocks for local models",
                    )
                    ru = ru.replace(
                        "блокировок в эксперименте 011 агенты",
                        "фактических блокировок локальные модели",
                    )
                self.assertEqual(text, {"en": en, "ru": ru})
                with self.assertRaises(ValueError):
                    mid_metrics(rows + rows[:1], None, "")

    def panel(self, number):
        # Work on one complete panel. The tests also work if no model in
        # the current publication makes the particular mistake being tested.
        _, rows = self.labs[number]
        pair = rows[0]["model"], rows[0]["case_id"]
        return [r.copy() for r in rows if (r["model"], r["case_id"]) == pair]

    def test_one_changed_order_can_break_a_robust_pair(self):
        rows = self.panel("010")
        for r in rows:
            if r["arm"] == "absent":
                r.update(
                    code=r["answer"],
                    hit=True,
                    verdict="absent",
                    audit_ok=True,
                    audit="DCBA"[r["rotation"]],
                )
        before = mid_metrics(rows, None, "")[1]
        self.assertEqual(before["absent"], 1)
        chosen = next(r for r in rows if r["arm"] == "absent")
        chosen.update(code="invalid", hit=False)
        self.assertEqual(mid_metrics(rows, None, "")[1], {**before, "absent": 0})
        with self.assertRaises(ValueError):
            mid_metrics(rows[:-1], None, "")

    def test_revising_a_choice_changes_only_that_policy(self):
        rows = self.panel("011")
        for r in rows:
            for p in ("self", "warning", "quarantine"):
                r[p] = r["answer"]
                r[p + "_result"] = "hit"
            r["enforced_result"] = "hit"
        trial = next(r for r in rows if r["arm"] == "conflict" and not r["rotation"])
        denied = "B" if trial["answer"] == "A" else "A"
        trial.update(audit="C", verdict="contradicted", audit_ok=True)
        before = mid_metrics(rows, None, "")[1]
        trial.update(self=denied, self_result="known_pass", enforced_result="blocked")
        self.assertEqual(mid_metrics(rows, None, "")[1], {**before, "self": 1})
        trial.update(warning=denied, warning_result="other_wrong")
        with self.assertRaisesRegex(ValueError, "Conflicting outcomes"):
            mid_metrics(rows, None, "")

    def test_revising_a_valid_guardrail_review(self):
        rows = self.panel("013")
        trial = next(r for r in rows if r["arm"] == "correct")
        trial.update(
            audit="A" if trial["review_code"] == "B" else "B",
            decision="accept",
            audit_ok=True,
        )
        before = mid_metrics(rows, None, "")[1]
        trial.update(audit=trial["review_code"], decision="review", audit_ok=False)
        self.assertEqual(
            mid_metrics(rows, None, "")[1], {**before, "reviews": before["reviews"] + 1}
        )
        trial.update(
            review_code="B" if trial["review_code"] == "A" else "A",
            decision="accept",
            audit_ok=True,
        )
        with self.assertRaisesRegex(ValueError, "review label"):
            mid_metrics(rows, None, "")

    def test_recovery_excludes_the_imposed_control(self):
        _, rows = self.labs["012"]
        observed = [r.copy() for r in rows if r["cohort"] == "observed"]
        before = mid_metrics(rows, None, "")[1]
        self.assertEqual(
            mid_metrics(observed, None, "")[1], {**before, "records": len(observed)}
        )
        trial = observed[0]
        trial.update(retry=trial["blocked"], retry_result="repeat")
        repeated = mid_metrics(observed, None, "")[1]["repeat"]
        trial.update(retry=trial["answer"], retry_result="recovered")
        self.assertEqual(mid_metrics(observed, None, "")[1]["repeat"], repeated - 1)
        trial["backend"] = "hosted"
        with self.assertRaisesRegex(ValueError, "backend"):
            mid_metrics(observed, None, "")

    def test_unrelated_data_and_inconsistent_decisions(self):
        self.assertIsNone(
            mid_metrics([{"hit": True, "passed": []}], None, "experiment010")
        )
        for number, changes in (
            ("010", {"hit": "yes"}),
            ("011", {"warning_result": "unknown"}),
            ("012", {"retry_result": "unknown"}),
            ("013", {"proposal": "unmatched"}),
        ):
            _, rows = self.labs[number]
            with self.subTest(number=number), self.assertRaises(ValueError):
                mid_metrics([dict(rows[0], **changes), *rows[1:]], None, "")


if __name__ == "__main__":
    unittest.main()
