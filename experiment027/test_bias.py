import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import (
    POLICIES,
    CLOUD,
    LOCAL,
    MODELS,
    OUT,
    cases,
    jobs,
    partition,
    PRIMARY,
    SIZES,
    sample,
    strata,
)  # noqa: E402
from replay import Tally, load, calls, profiles, totals  # noqa: E402


class Bias(unittest.TestCase):
    def test_positions(self):
        for m in MODELS:
            tasks = list(jobs(m))
            k = 4 if m in CLOUD else 2
            self.assertEqual(len(tasks), 128 * k)
            for start in range(0, len(tasks), k):
                group = tasks[start : start + k]
                self.assertEqual(len({r["answer"] for r in group}), k)
                self.assertEqual(len({r["case_id"] for r in group}), 1)

    def test_frozen_pair_and_new_orders(self):
        from experiment024.design import jobs as old
        from experiment025.design import jobs as last
        from experiment026.design import jobs as previous, PRIMARY as prior_pair

        self.assertEqual(PRIMARY, prior_pair)
        items = cases()
        for m in (CLOUD[0], LOCAL[0]):
            seen = {
                (c["case_id"], tuple(c["tests"]))
                for c in [*old(m), *last(m), *previous(m)]
            }
            for c in jobs(m):
                self.assertNotIn((c["case_id"], tuple(c["tests"])), seen)
                self.assertEqual(
                    c["tests"]["ABCD".index(c["answer"])],
                    items[int(c["case_id"][1:]) - 1]["test"],
                )

    def test_isolation(self):
        items = cases()
        for seed in (0, 1, 31, 4095):
            pools, held = partition(seed)
            self.assertEqual(len(held), 32)
            self.assertEqual(sorted(sum(pools, []) + held), list(range(128)))
            exclude = {t for i in held for t in items[i]["choices"]}
            # Ranking must work when no held-out pilot attributes are available.
            rows = [
                {}
                if i in held
                else dict(errors=i, disagreement=128 - i, double_misses=i)
                for i in range(128)
            ]
            groups = strata(seed, pools, rows)
            for n in SIZES:
                for p in POLICIES:
                    seq = list(sample(groups, n, p))
                    ids = {i for i, w, t in seq}
                    self.assertEqual(len(ids), n)
                    self.assertTrue(
                        exclude.isdisjoint(t for i in ids for t in items[i]["choices"])
                    )
                    for group in pools:
                        self.assertEqual(len(set(group) & ids), n // 4)
                        if p in ("weighted", "balanced"):
                            mass = [
                                sum(w for i, w, t in seq if t == j and i in group)
                                for j in range(3)
                            ]
                            self.assertEqual(len(set(mass)), 1)
                            self.assertGreater(mass[0], 0)
                a, b = (
                    [i for i, w, t in sample(groups, n, p)]
                    for p in ("tilted", "weighted")
                )
                self.assertEqual(a, b)

    def test_correct_known_bias(self):
        # Only the hardest third favors the left model. The other two tiers tie.
        pools, _ = partition(0)
        groups = strata(0, pools, [dict(errors=i) for i in range(128)])
        hard = {i for _, ranked, _ in groups for i in ranked[:8]}
        diff = [int(i in hard) * 4 for i in range(128)]

        def run(p):
            a, b = totals(diff, [4] * 128, sample(groups, 20, p))
            return a / b

        self.assertEqual(run("hard"), 1)
        self.assertEqual(run("tilted"), 0.6)
        self.assertEqual(run("weighted"), 1 / 3)
        self.assertEqual(run("balanced"), 1 / 3)

    def test_denominators(self):
        self.assertEqual(totals([1, -1], [2, 3], [(0, 3, 0), (1, 1, 1)]), (2, 9))
        with self.assertRaises(ValueError):
            totals([0], [0], [(0, 1, 0)])

    def test_bias_can_cancel(self):
        t = Tally()
        for v in (-1, 1):
            t.add((v, 4), (0, 4), (1, 4), (0, 4))
        t.add((0, 4), (0, 4), (1, 4), (0, 4))
        t.add((1, 4), (1, 4), (0, 4), (0, 4))
        r = t.row((PRIMARY[0], PRIMARY[1], "full", 20, "weighted"))
        self.assertEqual(r["bias_pp"], 0)
        self.assertEqual(r["mae_pp"], 12.5)
        self.assertEqual((r["closer"], r["farther"]), (1, 2))
        self.assertEqual((r["decisive"], r["accuracy"], r["risk"]), (3, 0.5, 0.5))

    def test_public_data(self):
        rows = load(OUT / "experiment027.jsonl")
        with self.assertRaises(ValueError):
            calls(rows[:-1], True)
        for k, v in [
            ("correct", not rows[0]["correct"]),
            ("input_tokens", -1),
            ("id", "D002"),
            ("prompt", "x"),
        ]:
            with self.assertRaises(AssertionError):
                calls([dict(rows[0], **{k: v})] + rows[1:], True)
        pilots = [r for r in rows if r["model"] in LOCAL]
        for source, row in zip(
            profiles(pilots), load(OUT / "experiment027-profiles.jsonl"), strict=True
        ):
            for k in ("errors", "double_misses", "disagreement", "case_id"):
                self.assertEqual(source[k], row[k])
        self.assertEqual(list(profiles(pilots)), list(profiles(rows)))
        with self.assertRaises(AssertionError):
            list(profiles(pilots[1:]))
        results = load(OUT / "experiment027-results.jsonl")
        self.assertEqual(
            len(
                {
                    (
                        r["left"],
                        r["right"],
                        r["mode"],
                        r["policy"],
                        r["size"],
                    )
                    for r in results
                }
            ),
            150,
        )
        for r in results:
            self.assertEqual(r["splits"], 4096)
            self.assertEqual(
                r["correct"] + r["wrong"] + r["tied"] + r["held_ties"], 4096
            )
            self.assertGreaterEqual(r["mae_pp"] + 1e-8, abs(r["bias_pp"]))
            self.assertEqual(r["risk"] is None, r["correct"] + r["wrong"] == 0)
