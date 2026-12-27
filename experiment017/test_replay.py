import unittest
from itertools import product
from lab import CLOUD, LOCAL, FEES, Episode, cases
from replay import grade, optimal, paths, sequence, score, MODELS


def fixture(m, j, policy="scan"):
    src = j["tasks"][0]["source"]
    e = Episode(j, None, src["interface"])
    for t in j["tasks"]:
        e.step(next(k for k, v in t["menu"].items() if v == policy))
        e.trace[-1].update(input_tokens=11, output_tokens=1)
    return e.record(m, src["backend"], src["revision"])


class Replay(unittest.TestCase):
    def test_hindsight_against_exhaustive(self):
        tasks = cases(LOCAL[0])[0]["tasks"][-4:]
        plans = []
        for ix in product(range(5), repeat=4):
            actions = [tuple(FEES)[i] for i in ix]
            spent = sum(FEES[k] for k in actions)
            loss = spent
            for task, k in zip(tasks, actions, strict=True):
                critical = task["critical"]
                if k == "defer":
                    loss += 100 * critical
                elif k != "review":
                    choice = "proposal" if k == "submit" else k + "_choice"
                    if task["source"][choice] != task["answer"]:
                        loss += 200 if critical else 20
            plans.append((loss, spent, ix))
        for b in (0, 2, 8, 10, 12, 16, 24):
            loss, spent, ix = min(p for p in plans if p[1] <= b)
            self.assertEqual(
                optimal(tasks, b), (loss, spent, [tuple(FEES)[i] for i in ix])
            )

    def test_calm_reveal(self):
        alert, surprise, clear, quiet = map(paths, cases(CLOUD[0])[:4])
        for c in (alert, surprise):
            self.assertEqual(c["adaptive"], c["reserve"])
            self.assertEqual(c["reserve"][11]["after"], 24)
            self.assertEqual(c["reserve"][-1]["after"], 0)
            self.assertEqual(
                sum(r["correct"] for r in c["reserve"] if r["critical"]), 2
            )
        self.assertEqual(clear["probe"], clear["adaptive"])
        self.assertEqual(clear["adaptive"][11]["after"], 0)
        self.assertEqual(quiet["adaptive"][:12], surprise["adaptive"][:12])
        self.assertEqual(quiet["adaptive"][-1]["after"], 16)

    def test_expensive_fallback(self):
        m = LOCAL[0]
        j = cases(m)[0]
        rows = grade(fixture(m, j), j)
        r = sequence(rows)
        self.assertEqual((r["blocked"], r["critical_blocked"]), (13, 2))
        self.assertEqual((r["fee"], r["balance12"], r["unused"]), (24, 0, 0))
        self.assertEqual(r["critical_wrong"], r["submit_critical_wrong"])
        self.assertEqual(r["api_units"], 0)

    def test_refresh_and_tamper(self):
        sample = [fixture(m, j, "review") for m in MODELS for j in cases(m)]
        rows, runs, scores = score(sample)
        self.assertEqual((len(rows), len(runs), len(scores)), (5120, 320, 40))
        self.assertEqual(sum(r["critical_tasks"] for r in runs), 320)
        self.assertEqual(score(rows[::-1], published=True), (rows, runs, scores))
        rows[3]["critical"] = True
        with self.assertRaises(AssertionError):
            score(rows, published=True)
        with self.assertRaises(AssertionError):
            score(rows[1:] + rows[-1:], published=True)
