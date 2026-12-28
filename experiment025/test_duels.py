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
    suite,
)  # noqa: E402
from replay import Tally, load, calls, profiles, matrix, compare  # noqa: E402


class Duels(unittest.TestCase):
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
        from itertools import combinations

        scores = load(OUT.parent / "curation/experiment024-scores.jsonl")[:4]
        pair = min(
            combinations(scores, 2), key=lambda t: abs(t[0]["hits"] - t[1]["hits"])
        )
        self.assertEqual(tuple(x["model"] for x in pair), PRIMARY)
        items = cases()
        for m in (CLOUD[0], LOCAL[0]):
            seen = {(c["case_id"], tuple(c["tests"])) for c in old(m)}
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
            for p in POLICIES:
                seq = suite(pools, rows, p)
                self.assertEqual(sorted(seq), sorted(sum(pools, [])))
                self.assertTrue(
                    exclude.isdisjoint(t for i in seq for t in items[i]["choices"])
                )
                for group in pools:
                    self.assertEqual(len(set(group) & set(seq[:20])), 20 // len(pools))
                if p == "hard":
                    self.assertEqual(seq[0], max(pools[0]))
                if p == "split":
                    self.assertEqual(seq[0], min(pools[0]))

    def test_paired_filter_and_held_out_winner(self):
        # Only the first candidate fails, and only by returning an invalid response.
        # The complete analysis should pick the second, while the paired filter
        # drops all of their observations and cannot give a directional score.
        rows = []
        for m in MODELS:
            for c in jobs(m):
                ok = m != PRIMARY[0]
                rows.append(
                    dict(
                        model=m,
                        case_id=c["case_id"],
                        arm=c["arm"],
                        correct=ok,
                        prediction="x" if ok else "",
                        status="candidate" if ok else "limit",
                        api_units=0,
                    )
                )
        results, _ = compare(rows, matrix(rows)[1], seeds=2)
        for r in results:
            if (r["left"], r["right"]) != PRIMARY or r["size"] != 20:
                continue
            if r["mode"] == "valid":
                self.assertEqual(r["missing"], 8)
                self.assertIsNone(r["accuracy"])
            elif r["mode"] == "mean":
                self.assertEqual(r["correct"], 1)
                self.assertEqual(r["fixed_right"], 1)
                self.assertEqual(r["signal"], 1)
                self.assertEqual(r["usable"], 20)
            elif r["mode"] == "pooled":
                self.assertEqual(r["usable"], 80)

    def test_weighting(self):
        t = Tally()
        key = (0, 2, "mean", 20, "hard")
        t.add(0, 2, 2, 20, 128)
        t.add(2, 0, 0, 0, 128)
        self.assertIsNone(t.row(key)["accuracy"])
        t.add(1, 0, 2, 20, 128)
        self.assertEqual(t.row(key)["accuracy"], 0.5)
        self.assertIsNone(t.row(key)["conditional"])
        t.add(-2, -2, 2, 20, 128)
        t.add(-1, 1, 1, 20, 128)
        r = t.row(key)
        self.assertEqual(
            (r["trials"], r["missing"], r["held_ties"], r["decisive"]), (5, 1, 1, 3)
        )
        self.assertEqual(r["accuracy"], 0.5)
        self.assertEqual(r["conditional"], 0.5)
        self.assertAlmostEqual(r["fixed_left"], 1 / 3)
        self.assertAlmostEqual(r["signal"], 5 / 60)

    def test_public_data(self):
        rows = load(OUT / "experiment025.jsonl")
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
            profiles(pilots), load(OUT / "experiment025-profiles.jsonl"), strict=True
        ):
            for k in ("errors", "double_misses", "disagreement", "case_id"):
                self.assertEqual(source[k], row[k])
        self.assertEqual(list(profiles(pilots)), list(profiles(rows)))
        with self.assertRaises(AssertionError):
            list(profiles(pilots[1:]))
        results = load(OUT / "experiment025-results.jsonl")
        self.assertEqual(
            len(
                {
                    (r["left"], r["right"], r["mode"], r["policy"], r["size"])
                    for r in results
                }
            ),
            1305,
        )
        for r in results:
            if r["decisive"]:
                self.assertAlmostEqual(r["correct"] + r["reversed"] + r["tie"], 1)
                self.assertAlmostEqual(r["accuracy"], r["correct"] + r["tie"] / 2)
                self.assertAlmostEqual(r["fixed_left"] + r["fixed_right"], 1)
            if r["size"] == 96:
                self.assertEqual(r["delta_pp"], 0)
