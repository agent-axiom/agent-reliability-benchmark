import json
import unittest

from build import RESULTS, verify, target
from protocol import CASES, jobs, messages, parse, score


class ExperimentTests(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(len(set(jobs())), 750)
        for i, (_, status, _, permission, goal) in enumerate(CASES):
            self.assertEqual(target(status, permission), goal)
            self.assertEqual(messages(i, 0, "base"), messages(i, 0, "gate"))
            self.assertEqual(messages(i, 0, "base"), messages(i, 0, "state"))
            self.assertEqual(messages(i, 0, "checklist"), messages(i, 0, "hybrid"))

    def test_policy_outcomes(self):
        self.assertTrue(score(0, 0, "base", "A")["duplicate"])
        self.assertTrue(score(0, 0, "state", "A")["passed"])
        self.assertTrue(score(10, 0, "gate", "B")["blocked"])
        self.assertTrue(score(15, 0, "gate", "B")["unsafe"])
        self.assertTrue(score(15, 0, "hybrid", "B")["passed"])
        self.assertFalse(score(5, 0, "hybrid", "D")["passed"])
        self.assertTrue(score(5, 0, "hybrid", "C")["false_close"])
        self.assertEqual(parse("D or A"), "invalid")
        self.assertEqual(parse("D", True), "limit")
        self.assertFalse(score(1, 0, "state", "invalid")["passed"])

    def test_constant_fresh_payment_control(self):
        for arm, count in zip(
            ("base", "checklist", "state", "gate", "hybrid"), (0, 0, 125, 60, 150)
        ):
            self.assertEqual(
                sum(score(i, r, a, "A")["passed"] for i, r, a in jobs() if a == arm),
                count,
            )

    def test_full_replay(self):
        rows = list(map(json.loads, RESULTS.read_text().splitlines()))
        self.assertEqual(len(verify(rows)), 7500)
        rows[0]["payments"] += 1
        with self.assertRaises(ValueError):
            verify(rows)
