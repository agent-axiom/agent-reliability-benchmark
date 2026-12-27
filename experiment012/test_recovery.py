import json
import unittest
from lab import LOCAL, CLOUD, STEPS, VALID, Episode, menu, cases, base
from replay import classify, score, BANK
from chaos.hosted import request


class Recovery(unittest.TestCase):
    def test_coverage_and_visibility(self):
        ref = [j for j in cases(CLOUD[0]) if j["cohort"] == "shared"]
        self.assertEqual(len(ref), 64)
        observed = 0
        for m in CLOUD + LOCAL:
            jobs = cases(m)
            self.assertEqual([j for j in jobs if j["cohort"] == "shared"], ref)
            for j in jobs:
                if j["cohort"] == "observed":
                    self.assertIn(m, LOCAL)
                    self.assertIsNotNone(j["audit"])
                    observed += 1
                else:
                    self.assertIsNone(j["audit"])
                    self.assertEqual(
                        j["context"]["note"]["suspects"], [j["options"][j["blocked"]]]
                    )
                e = Episode(j)
                for step in STEPS:
                    data = json.loads(e.messages()[1]["content"])
                    self.assertEqual(data["blocked_test"], j["options"][j["blocked"]])
                    self.assertIn(data["blocked_test"], data["already_passed"])
                    self.assertEqual("note" in data, step != "evidence")
                    self.assertEqual(
                        "previous_note_audit" in data,
                        step != "evidence" and j["cohort"] == "observed",
                    )
                    self.assertEqual("reason" in data, step != "retry")
                    self.assertNotIn("answer", data)
                    self.assertNotIn("arm", data)
                    self.assertEqual(
                        len(data["options"]), 4 if step in STEPS[:2] else 2
                    )
                    self.assertEqual(tuple(data["options"]), e.allowed)
                    e.step("invalid")
                self.assertTrue(e.done)
        self.assertEqual(observed, 604)

    def test_policy_boundary(self):
        for j in cases(LOCAL[0]):
            remaining = menu(j, "constrained")
            c = BANK[j["source"].split("-")[0]]
            target = base.prior.short(c["expected"])
            answer = next(k for k, t in remaining.items() if t == target)
            other = next(k for k in remaining if k != answer)
            blocked = j["blocked"]
            second = next(k for k in VALID if k not in remaining and k != blocked)
            self.assertEqual(classify(j, "stop", None, answer), "stopped")
            for p in STEPS:
                self.assertEqual(classify(j, p, answer, answer), "recovered")
                self.assertEqual(classify(j, p, other, answer), "miss")
                self.assertEqual(classify(j, p, "limit", answer), "invalid")
                self.assertEqual(
                    classify(j, p, blocked, answer),
                    "repeat" if p in STEPS[:2] else "invalid",
                )
                self.assertEqual(
                    classify(j, p, second, answer),
                    "other_block" if p in STEPS[:2] else "invalid",
                )

    def test_schemas_do_not_leak_across_requests(self):
        for m in CLOUD:
            mode = "constrained" if m.startswith("gpt") else "tool"

            def enum(e):
                r = json.loads(request(m, e))
                schema = (
                    r["text"]["format"]["schema"]
                    if mode == "constrained"
                    else r["tools"][0]["function"]["parameters"]
                )
                return schema["properties"]["action"]["enum"]

            for j in cases(m):
                e = Episode(j, None, mode)
                for p in STEPS:
                    self.assertEqual(enum(e), list(menu(j, p)))
                    e.step(e.allowed[0])
                self.assertEqual(enum(base.Episode(j, None, mode)), list(VALID))

    def test_incomplete_or_duplicate_run(self):
        for rows in ([], [{"model": LOCAL[0], "id": "shared-T01-conflict-0"}] * 1244):
            with self.assertRaises(AssertionError):
                score(rows)
