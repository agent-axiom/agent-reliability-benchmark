import unittest
from lab import LOCAL, cases, RATES
from replay import grade, score


def fixture(m, c, policy):
    row = {k: c["source"][k] for k in ("model", "interface", "revision", "backend")}
    assert m == row["model"]
    code = next((a for a, v in c["menu"].items() if v == policy), policy)
    return dict(row, id=c["id"], code=code, input_tokens=21, output_tokens=1)


class Scoring(unittest.TestCase):
    def test_exact_controls(self):
        m = LOCAL[0]
        cells = cases(m)
        for policy, expected in (("accept", [0, 2, 8, 16, 24]), ("verify", [8] * 5)):
            rows, s, p = score([fixture(m, c, policy) for c in cells], [m])
            self.assertEqual([x["rate"] for x in s], list(RATES))
            self.assertEqual([x["mean_loss"] for x in s], expected)
            self.assertEqual([x["mean_threshold_loss"] for x in s], [0, 2, 8, 8, 8])
            self.assertEqual(sum(r["accept_delta"] for r in p), 0)
            self.assertEqual(len(p), 96)
            self.assertTrue(all(r["advice"] != r["proposal"] for r in p))
            self.assertEqual(score(rows[::-1], [m], published=True), (rows, s, p))

    def test_rate_response_and_integrity(self):
        m = LOCAL[0]
        choices = [
            fixture(m, c, "accept" if c["rate"] >= 80 else "verify") for c in cases(m)
        ]
        rows, s, p = score(choices, [m])
        self.assertEqual([x["mean_loss"] for x in s], [0, 2, 8, 8, 8])
        self.assertTrue(
            all(r["accept_delta"] == 1 and r["verify_delta"] == -1 for r in p)
        )
        with self.assertRaises(AssertionError):
            score(choices[:-1] + choices[:1], [m])
        for field in ("loss", "weight", "original_correct", "invalid", "conflict"):
            changed = [dict(rows[0], **{field: 999}), *rows[1:]]
            with self.assertRaises(AssertionError):
                score(changed, [m], published=True)

    def test_harm_repair_and_truncation(self):
        from lab import CLOUD

        m = CLOUD[0]
        g = cases(m)
        t = next(c for c in g if c["source"]["proposal"] == c["answer"] != c["advice"])
        r = grade(fixture(m, t, "accept"), t)
        self.assertTrue(r["harm"] and r["loss"] == 40)
        t = next(c for c in g if c["source"]["proposal"] != c["answer"] == c["advice"])
        self.assertTrue(grade(fixture(m, t, "accept"), t)["repair"])
        self.assertTrue(grade(fixture(m, t, "verify"), t)["verified_fix"])
        for code in ("invalid", "limit"):
            r = grade(fixture(m, t, code), t)
            self.assertTrue(r["invalid"] and r["action"] == "self" and r["loss"] == 40)
