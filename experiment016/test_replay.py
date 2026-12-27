import unittest
from itertools import product
from lab import CLOUD, LOCAL, PRICES, STEPS, Episode, cases, prior
from replay import grade, optimal, paths, sequence, score, MODELS
from cloud.protocol import RATES


def fixture(m, j):
    src = j["tasks"][0]["source"]
    e = Episode(j, None, src["interface"])
    for t in j["tasks"]:
        e.step(next(k for k, v in t["menu"].items() if v == "scan"))
        e.trace[-1].update(input_tokens=11, output_tokens=1)
    return e.record(m, src["backend"], src["revision"])


class Replay(unittest.TestCase):
    def test_oracle_vs_exhaustive(self):
        tasks = cases(LOCAL[0])[0]["tasks"][:4]
        paths = []
        for ix in product(range(5), repeat=4):
            policies = [prior.POLICIES[i] for i in ix]
            spent = sum(PRICES[k] for k in policies)
            loss = sum(
                t["source"][k + "_loss"] for t, k in zip(tasks, policies, strict=True)
            )
            paths.append((loss, spent, ix))
        for b in (0, 2, 8, 10, 12, 16, 24, 32, 64):
            loss, spent, ix = min(p for p in paths if p[1] <= b)
            self.assertEqual(
                optimal(tasks, b), (loss, spent, [prior.POLICIES[i] for i in ix])
            )

    def test_spending_schedule(self):
        m = CLOUD[0]
        for j in cases(m)[:4]:
            b = j["budget"]
            p = paths(j)
            self.assertEqual(sum(r["fee"] for r in p["probe"]), min(b, 32))
            self.assertEqual(sum(r["fee"] for r in p["paced"]), b)
            interval = 128 // b
            self.assertEqual(
                [i for i, r in enumerate(p["paced"]) if r["action"] == "scan"],
                list(range(interval // 2, 16, interval)),
            )
            rows = grade(fixture(m, j), j)
            run = sequence(rows)
            self.assertEqual(run["fee"], b)
            self.assertEqual(run["empty_by_eight"], 1)
            self.assertEqual(run["blocked"], 16 - b // 8)
            self.assertEqual(run["api_units"], len(STEPS) * RATES[m].price(11, 1))
            self.assertEqual(
                run["submit_loss"], sum(t["source"]["submit_loss"] for t in j["tasks"])
            )
            for r in rows:
                self.assertEqual(r["after"], max(0, b - r["step"] * 8))

    def test_independent_rejections(self):
        j = cases(LOCAL[0])[0]
        for t in j["tasks"]:
            t["source"]["action"] = "scan"
        j["tasks"][0]["source"]["action"] = "invalid"
        path = paths(j)["independent"]
        self.assertTrue(path[0]["invalid"])
        self.assertEqual(path[1]["action"], "scan")
        self.assertTrue(all(r["blocked"] and r["action"] == "submit" for r in path[2:]))

    def test_unused_probe_credits(self):
        m = CLOUD[0]
        j = cases(m)[0]
        raw = fixture(m, j)
        for i, (task, evt) in enumerate(zip(j["tasks"], raw["events"], strict=True)):
            task["source"]["proposal"] = next(
                k for k in task["tests"] if k != task["answer"]
            )
            task["source"]["probe_choice"] = task["answer"]
            evt["code"] = (
                next(k for k, v in task["menu"].items() if v == "submit")
                if i < 6
                else "limit"
            )
        self.assertEqual(sequence(grade(raw, j))["spare_probe_fixes"], 4)
        for evt in raw["events"][1:]:
            evt["code"] = "invalid"
        self.assertEqual(sequence(grade(raw, j))["spare_probe_fixes"], 1)

    def test_round_trip(self):
        raw = [fixture(m, j) for m in MODELS for j in cases(m)]
        decisions, runs, scores = score(raw)
        self.assertEqual((len(decisions), len(runs), len(scores)), (5120, 320, 40))
        self.assertEqual(
            score(list(reversed(decisions)), published=True), (decisions, runs, scores)
        )
        with self.assertRaises(AssertionError):
            score(decisions[:-1] + decisions[:1], published=True)
        decisions[3]["after"] += 2
        with self.assertRaises(AssertionError):
            score(decisions, published=True)
