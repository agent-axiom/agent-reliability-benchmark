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
    PRIOR,
    decisions,
    suite,
)  # noqa: E402
from replay import Tally, load, calls, profiles, matrix, compare  # noqa: E402


class Abstain(unittest.TestCase):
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
        from itertools import combinations

        scores = load(OUT.parent / "duels/experiment025-scores.jsonl")[:4]
        self.assertEqual(
            PRIOR, tuple(r["model"] for r in sorted(scores, key=lambda r: -r["hits"]))
        )
        pair = min(
            combinations(scores, 2), key=lambda t: abs(t[0]["hits"] - t[1]["hits"])
        )
        self.assertEqual(tuple(x["model"] for x in pair), PRIMARY)
        items = cases()
        for m in (CLOUD[0], LOCAL[0]):
            seen = {(c["case_id"], tuple(c["tests"])) for c in [*old(m), *last(m)]}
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

    def test_votes(self):
        for m in (1, -1):

            def rule(x):
                return decisions([m * v for v in x], -m)

            self.assertEqual(rule([1, 1, 1, 0])["three"], m)
            self.assertEqual(rule([1, 1, 1, 0])["all"], 0)
            self.assertEqual(rule([1, 1, 1, 1])["all"], m)
            self.assertEqual(rule([1, 1, 1, -4])["three"], 0)
            self.assertEqual(rule([1, 1, 1, -3])["pooled"], 0)
            self.assertEqual(rule([1, 1, 1, -3])["first"], m)
            self.assertEqual(rule([1, 1, 1, 1])["gap4"], m)
            self.assertEqual(rule([1, 1, 1, 4])["gap8"], 0)
            self.assertEqual(rule([1, 1, 1, 5])["gap8"], m)
            self.assertEqual(rule([0, 0, 0, 0])["prior"], -m)

    def test_unscored_ties_and_abstentions(self):
        t, b = Tally(), Tally()
        key = (2, 3, "full", 20, "hard", "three")
        for ref, base, pick in [(0, 1, 1), (1, 1, 0), (1, -1, 0), (-1, -1, 0)]:
            t.add(ref, pick, base)
            b.add(ref, base, base)
        r = t.row(key, b)
        self.assertEqual((r["picks_on_ties"], r["decisive"], r["coverage"]), (1, 3, 0))
        self.assertIsNone(r["risk"])
        self.assertFalse(r["target"])
        self.assertEqual(r["loss"], 0.2)
        self.assertEqual((r["wrong_withheld"], r["correct_withheld"]), (1, 2))
        for _ in range(3):
            t.add(-1, -1, -1)
            b.add(-1, -1, -1)
        r = t.row(key, b)
        self.assertTrue(r["target"])
        self.assertEqual((r["risk"], r["coverage"]), (0, 0.5))

    def test_invalid_pair(self):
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
            if (r["left"], r["right"]) != PRIMARY or r["rule"] != "three":
                continue
            if r["mode"] == "valid":
                self.assertEqual(r["held_ties"], 2)
                self.assertIsNone(r["risk"])
            else:
                self.assertEqual(r["correct"], 2)
                self.assertEqual(r["risk"], 0)
                self.assertFalse(r["target"])

    def test_public_data(self):
        rows = load(OUT / "experiment026.jsonl")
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
            profiles(pilots), load(OUT / "experiment026-profiles.jsonl"), strict=True
        ):
            for k in ("errors", "double_misses", "disagreement", "case_id"):
                self.assertEqual(source[k], row[k])
        self.assertEqual(list(profiles(pilots)), list(profiles(rows)))
        with self.assertRaises(AssertionError):
            list(profiles(pilots[1:]))
        results = load(OUT / "experiment026-results.jsonl")
        self.assertEqual(
            len(
                {
                    (
                        r["left"],
                        r["right"],
                        r["mode"],
                        r["policy"],
                        r["size"],
                        r["rule"],
                    )
                    for r in results
                }
            ),
            504,
        )
        for r in results:
            self.assertEqual(r["splits"], 4096)
            self.assertEqual(
                r["correct"] + r["wrong"] + r["deferred"] + r["held_ties"], 4096
            )
            self.assertLessEqual(r["picks_on_ties"], r["held_ties"])
            self.assertEqual(r["risk"] is None, r["correct"] + r["wrong"] == 0)
