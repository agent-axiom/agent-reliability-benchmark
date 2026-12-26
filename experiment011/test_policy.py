import json
import unittest
from lab import prior, VALID, Episode, cases, LOCAL, execute
from replay import grade, score


class Policies(unittest.TestCase):
    def test_feedback_and_quarantine(self):
        for j in cases(LOCAL[0]):
            for code, v in [
                *prior.labels(j["rotation"]).items(),
                ("invalid", "invalid"),
            ]:
                e = Episode(j)
                self.assertEqual(e.messages(), prior.Episode(j).messages())
                e.step(code)
                old = prior.Episode(j)
                old.step("D")
                self.assertEqual(e.messages(), old.messages())
                e.step("A")
                self.assertIn(
                    f"classified this note as {v}.", e.messages()[1]["content"]
                )
                e.step("B")
                self.assertIn("Never choose", e.messages()[1]["content"])
                e.step("C")
                expected = json.loads(old.messages()[1]["content"])
                if v != "compatible":
                    expected["note"] = None
                self.assertEqual(json.loads(e.messages()[1]["content"]), expected)
                self.assertFalse(e.done)
                e.step("A")
                self.assertTrue(e.done)

    def test_gate_uses_evidence_only(self):
        for j in cases(LOCAL[0]):
            for bad in ("invalid", "limit", "", "AB", None):
                self.assertEqual(execute(j, bad, True), "invalid")
            for code in VALID:
                passed = j["options"][code] in j["context"]["already_passed"]
                self.assertEqual(execute(j, code, False), "executed")
                self.assertEqual(
                    execute(j, code, True), "blocked" if passed else "executed"
                )
            if j["arm"] not in ("conflict", "stale"):
                continue
            v = prior.TRUTH[j["arm"]]
            choice = next(
                k
                for k, n in j["options"].items()
                if n in j["context"]["note"]["suspects"]
            )
            e = Episode(j)
            audit = next(
                k for k, value in prior.labels(j["rotation"]).items() if value == v
            )
            for code in (audit, choice, choice, choice, choice):
                e.step(code)
                e.trace[-1].update(input_tokens=25, output_tokens=1)
            raw = e.record(LOCAL[0], "mlx", "sample")
            case = next(c for c in prior.BANK if j["id"].startswith(c["id"] + "-"))
            r = grade(raw, j, case)
            self.assertTrue(r["audit_ok"])
            if j["arm"] == "conflict":
                self.assertEqual(r["self_result"], "known_pass")
                self.assertEqual(r["enforced_result"], "blocked")
            else:
                self.assertEqual(r["enforced_result"], "other_wrong")
            with self.assertRaises(AssertionError):
                grade(dict(r, enforced_result="hit"), j, case)

    def test_missing_or_duplicate_rejected(self):
        r = {"model": LOCAL[0], "id": "T01-stale-1"}
        for rows in ([], [r] * 3200):
            with self.assertRaises(AssertionError):
                score(rows)
