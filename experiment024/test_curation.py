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
    profile,
    suite,
)  # noqa: E402
from replay import evaluate, load, calls, cross, experiment  # noqa: E402


class Curation(unittest.TestCase):
    def test_positions(self):
        for m in MODELS:
            tasks = list(jobs(m))
            k = 4 if m in CLOUD else 2
            self.assertEqual(len(tasks), 128 * k)
            for start in range(0, len(tasks), k):
                group = tasks[start : start + k]
                self.assertEqual(len({r["answer"] for r in group}), k)
                self.assertEqual(len({r["case_id"] for r in group}), 1)

    def test_local_only(self):
        rows = [
            dict(model=m, id=r["id"], output=r["answer"], status="candidate")
            for m in LOCAL
            for r in jobs(m)
        ]
        self.assertTrue(all(r["errors"] == 0 for r in profile(rows)))
        for extra in (rows[0], dict(rows[0], model=CLOUD[0])):
            with self.assertRaises(AssertionError):
                profile(rows[:-1] + [extra])
        with self.assertRaises(AssertionError):
            profile(rows[1:])

    def test_isolation(self):
        items = cases()
        for seed in (0, 1, 31, 4095):
            for pools, held in [partition(seed)] + [cross(seed, j) for j in range(4)]:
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
                for p in POLICIES:
                    seq = suite(pools, rows, p)
                    self.assertEqual(sorted(seq), sorted(sum(pools, [])))
                    self.assertTrue(
                        exclude.isdisjoint(t for i in seq for t in items[i]["choices"])
                    )
                    for group in pools:
                        self.assertEqual(
                            len(set(group) & set(seq[:24])), 24 // len(pools)
                        )
                    if p == "hard":
                        self.assertEqual(seq[0], max(pools[0]))
                    if p == "split":
                        self.assertEqual(seq[0], min(pools[0]))

    def test_weighting(self):
        self.assertEqual(
            evaluate([8, 8, 7, 1], [124, 123, 128, 128]), ((0.5, 0, 4.5, 1), [0, 1])
        )
        profiles = [dict(errors=0, disagreement=0, double_misses=0) for _ in range(128)]
        rows, _ = experiment(profiles, [[0] * 4] * 4, 2, 1)
        for r in rows:
            self.assertEqual(r["pick_share"], [0.25] * 4)
            self.assertEqual(r["near"], 1)
            self.assertEqual(r["tied"], 1)
            self.assertEqual(r["delta_pp"], 0)

    def test_public_data(self):
        rows = load(OUT / "experiment024.jsonl")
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
            profile(pilots), load(OUT / "experiment024-profiles.jsonl"), strict=True
        ):
            self.assertEqual(source, {k: row[k] for k in source})
