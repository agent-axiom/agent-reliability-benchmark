import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import bank, jobs, MODELS, OUT, partition, order, POLICIES, pilot, messages  # noqa: E402
from replay import evaluate, suites, load, calls, experiment  # noqa: E402


class Reliability(unittest.TestCase):
    def test_fresh(self):
        for model in MODELS:
            prompts = [str(messages(c)) for c in [*jobs(model), *pilot.jobs(model)]]
            self.assertEqual(len(set(prompts)), 512)
        self.assertEqual(load(OUT / "experiment023-cases.jsonl"), bank())

    def test_partition(self):
        items = bank()
        for seed in (0, 31, 4095):
            for h, n in ((16, 100), (32, 96)):
                pools, hold = partition(seed, h)
                self.assertEqual(len(hold), h)
                available = sum(pools, [])
                self.assertEqual(sorted(available + hold), list(range(128)))
                blocked = {t for i in hold for t in items[i]["choices"]}
                self.assertTrue(
                    blocked.isdisjoint(
                        t for i in available for t in items[i]["choices"]
                    )
                )
                # Erase all pilot attributes on the holdout. No ranking can read them.
                safe = [{} if i in hold else c for i, c in enumerate(items)]
                for policy in POLICIES:
                    small, large = list(suites(pools, safe, policy, (20, n)))
                    self.assertEqual(small[1] & large[1], small[1])
                    for group in pools:
                        self.assertEqual(sum((small[1] >> i) & 1 for i in group), 5)
                        self.assertEqual(
                            sum((large[1] >> i) & 1 for i in group), n // 4
                        )

    def test_ranking(self):
        pool = [2, 0, 1]
        items = [
            dict(errors=6, local_errors=0, cloud_disagreements=1),
            dict(errors=6, local_errors=1, cloud_disagreements=2),
            dict(errors=4, local_errors=4, cloud_disagreements=0),
        ]
        self.assertEqual(order(pool, items, "hard"), [0, 1, 2])
        self.assertEqual(order(pool, items, "split"), [1, 0, 2])
        self.assertEqual(order(pool, items, "local"), [2, 1, 0])
        self.assertEqual(order(pool, items, "easy"), [2, 0, 1])

    def test_ties(self):
        self.assertEqual(evaluate([7, 7, 6], [29, 31, 32]), ((0.5, 0, 2, 1), [0, 1]))
        results, freq = experiment(bank(), [[0] * 10] * 2, 3)
        self.assertEqual(len(results), 125)
        for r in results:
            self.assertEqual(r["exact"], 1)
            self.assertEqual(r["near_delta_pp"], 0)
            self.assertEqual(
                r["pick_share"],
                [0.25] * 4 + [0] * 6 if r["mode"] == "cloud_only" else [0.1] * 10,
            )
        for policy in POLICIES:
            self.assertEqual(sum(f[policy] for f in freq), 60)

    def test_corruption(self):
        rows = load(OUT / "experiment023.jsonl")
        with self.assertRaises(ValueError):
            calls(rows[:-1], True)
        for k, v in [
            ("correct", not rows[0]["correct"]),
            ("input_tokens", -2),
            ("id", "D001-original"),
            ("prompt", "x"),
        ]:
            with self.assertRaises(AssertionError):
                calls([dict(rows[0], **{k: v})] + rows[1:], True)
