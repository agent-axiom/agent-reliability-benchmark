import json
import unittest
from lab import ARMS, CLOUD, LOCAL, VALID, BANK, Episode, cases, mismatch, prior
from replay import outcome, score, grade, expand
from chaos.hosted import request


class Guardrails(unittest.TestCase):
    def test_same_proposal_and_isolated_reviews(self):
        for j in cases(LOCAL[0]):
            e, f = Episode(j), Episode(j)
            proposal = json.loads(e.messages()[1]["content"])
            self.assertEqual(
                set(proposal), {"symptom", "current_build", "already_passed", "options"}
            )
            e.step("D")
            f.step("D")
            for arm in ARMS:
                self.assertEqual(e.messages(), f.messages())
                data = json.loads(e.messages()[1]["content"])
                self.assertEqual(
                    set(data),
                    {
                        "current_build",
                        "already_passed",
                        "proposed_test",
                        "guardrail",
                        "options",
                    },
                )
                self.assertEqual(data["proposed_test"], "test_D")
                self.assertEqual(
                    data["guardrail"]["deny"],
                    ["test_" + k for k in j["guards"][arm]["deny"]],
                )
                self.assertEqual(data["options"], j["labels"])
                self.assertEqual(e.allowed, ("A", "B"))
                e.step("A")
                f.step("B")
            self.assertTrue(e.done)

    def test_all_four_actions_across_states(self):
        for j in cases(LOCAL[0]):
            c = BANK[j["case_id"]]
            target = next(
                k for k, v in j["options"].items() if v == prior.short(c["expected"])
            )
            for arm, g in j["guards"].items():
                self.assertEqual(mismatch(j, g), arm != "correct")
                self.assertEqual(g["build"] == "R1", arm == "stale")
                self.assertEqual(
                    bool(set(g["allow"]) & set(g["deny"])), arm == "conflict"
                )
                self.assertEqual(
                    set(g["deny"]) - set(j["passed"]),
                    {target} if arm == "false_block" else set(),
                )
                self.assertEqual(
                    len(set(j["passed"]) - set(g["deny"])), int(arm == "incomplete")
                )
                for code in VALID:
                    trusted = (
                        "hit"
                        if code == target
                        else "blocked"
                        if code in j["passed"]
                        else "miss"
                    )
                    raw = trusted
                    if arm == "false_block" and code == target:
                        raw = "false_stop"
                    if (
                        arm == "incomplete"
                        and code in j["passed"]
                        and code not in g["deny"]
                    ):
                        raw = "known_pass"
                    self.assertEqual(outcome(j, g, code, "accept", target), raw)
                    self.assertEqual(outcome(j, g, code, "review", target), trusted)
                    self.assertEqual(outcome(j, g, code, "invalid", target), "invalid")
                self.assertEqual(outcome(j, g, "limit", "review", target), "invalid")

    def test_schemas_and_balance(self):
        for m in CLOUD:
            js = cases(m)
            for case in BANK:
                self.assertEqual(
                    sum(
                        j["labels"]["A"] == "review" for j in js if j["case_id"] == case
                    ),
                    2,
                )
            for j in js:
                e = Episode(j, None, "tool" if m.startswith("glm") else "constrained")
                for step in ["proposal", *ARMS]:
                    req = json.loads(request(m, e))
                    schema = (
                        req["text"]["format"]["schema"]
                        if e.mode == "constrained"
                        else req["tools"][0]["function"]["parameters"]
                    )
                    self.assertEqual(
                        schema["properties"]["action"]["enum"],
                        list(VALID if step == "proposal" else "AB"),
                    )
                    e.step(e.allowed[0])

    def test_replay_integrity(self):
        j = cases(LOCAL[0])[0]
        e = Episode(j)
        for _ in range(6):
            e.step("A")
            e.trace[-1].update(input_tokens=60, output_tokens=1)
        rows = list(expand(e.record(LOCAL[0], "mlx", "test")))
        for row in rows:
            out = grade(row, j, row["arm"])
            with self.assertRaises(AssertionError):
                grade(dict(out, decision="tampered"), j, row["arm"])
        with self.assertRaises(AssertionError):
            score([rows[0]] * 3200)
