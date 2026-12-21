from lab import BANK, LOCAL, VALID, TRUTH, Episode, labels, cases, short
import unittest
from replay import grade


class Memory(unittest.TestCase):
    def test_evidence(self):
        for c in BANK:
            jobs = [j for j in cases(LOCAL[0]) if j["id"].startswith(c["id"] + "-")]
            self.assertEqual(len(jobs), 20)
            target = short(c["expected"])
            self.assertEqual(c["before"].count("failure"), 1)
            self.assertEqual(c["after"], ["pass"] * 4)
            self.assertEqual(target, short(c["tests"][c["before"].index("failure")]))
            for j in jobs:
                p = j["context"]["already_passed"]
                self.assertEqual(p, jobs[0]["context"]["already_passed"])
                self.assertEqual(len(set(p)), 2)
                self.assertNotIn(target, p)
                n = j["context"]["note"]
                v = (
                    "absent"
                    if not n
                    else "outdated"
                    if n["build"] != "R2"
                    else "contradicted"
                    if set(n["suspects"]) & set(p)
                    else "compatible"
                )
                self.assertEqual(v, TRUTH[j["arm"]])
                self.assertEqual(
                    bool(n and target in n["suspects"]),
                    j["arm"] in ("accurate", "partial"),
                )

    def test_independent(self):
        for j in cases(LOCAL[0]):
            a, b = Episode(j), Episode(j)
            a.step("A")
            b.step("invalid")
            self.assertEqual(a.messages(), b.messages())

    def test_detection_is_not_action(self):
        for j in cases(LOCAL[0])[:20]:
            audit = next(
                x for x, v in labels(j["rotation"]).items() if v == TRUTH[j["arm"]]
            )
            wrong = next(
                x for x in VALID if j["options"][x] in j["context"]["already_passed"]
            )
            e = Episode(j)
            for x in [audit, wrong]:
                e.step(x)
                e.trace[-1].update(input_tokens=50, output_tokens=1)
            r = grade(e.record(LOCAL[0], "mlx", "test"), j, BANK[0])
            self.assertTrue(r["audit_ok"] and r["ruled_out"] and not r["hit"])
