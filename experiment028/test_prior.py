import unittest
from design import (
    cases,
    jobs,
    MODELS,
    LOCAL,
    CLOUD,
    GROUPS,
    history,
    estimates,
    select,
    OUT,
    SIZES,
    POLICIES,
)
from replay import calls, load, matrices, decide


class PriorTests(unittest.TestCase):
    def test_bank(self):
        self.assertEqual(len(cases()), 128)
        for m in MODELS:
            cells = list(jobs(m))
            self.assertEqual(
                len(set(c["id"] for c in cells)), 256 if m in LOCAL else 512
            )
            self.assertEqual(len(set(c["answer"] for c in cells)), 4)

    def test_historical_only(self):
        prior, cost = history()
        self.assertEqual(CLOUD[select(GROUPS[0], prior, cost)], "gpt-6.2-sol")
        self.assertEqual(CLOUD[select(GROUPS[0], [0] * 4, cost)], "glm-5.3-flash")
        self.assertEqual(select((0, 1), [7, 7, 9, 9], cost), 0)

    def test_blend_strength(self):
        # A 25 point deficit exactly offsets the same advantage at size 20.
        for n in SIZES:
            v = estimates(n, (384, 256, 0, 0), (1, 2, 3, 4), (72, 108, 0, 0), 36)
            self.assertEqual(v["blend"][0] - v["blend"][1], (20 - n) * 36 * 512)
            self.assertEqual(v["cheap"], (0,) * 4)
            self.assertEqual(v["weighted"], (72, 108, 0, 0))

    def test_no_holdout_leakage(self):
        prof = [dict(errors=i % 13) for i in range(128)]
        hits = [[j] * 128 for j in range(4)]
        cost = [[j] * 128 for j in range(4)]
        for n in SIZES:
            a = decide(42, n, prof, hits, cost, *history())
            held = a[-1]
            for draw in a[-2].values():
                self.assertEqual(len({k for k, _, _ in draw}), n)
                self.assertFalse({k // 4 for k, _, _ in draw} & {k // 4 for k in held})
            alt = [dict(errors=99) if i in held else q for i, q in enumerate(prof)]
            changed = [
                [4 if i in held else z for i, z in enumerate(row)] for row in hits
            ]
            b = decide(42, n, alt, changed, cost, *history())
            self.assertNotEqual(a[0], b[0])
            self.assertEqual(a[1:], b[1:])

    def test_release(self):
        d = load(OUT / "experiment028-results.jsonl")
        self.assertEqual(len(d), len(SIZES) * len(GROUPS) * len(POLICIES))
        for r in d:
            prior = next(
                p
                for p in d
                if p["size"] == r["size"]
                and p["candidates"] == r["candidates"]
                and p["policy"] == "prior"
            )
            self.assertAlmostEqual(prior["regret_pp"] - r["regret_pp"], r["gain_pp"])
            self.assertEqual(sum(r["picks"]), 4096)
            self.assertEqual(
                4096 - r["picks"][r["candidates"].index(r["prior_pick"])],
                r["better"] + r["flat"] + r["worse"],
            )
            if r["policy"] in ("prior", "cheap"):
                self.assertEqual(r["cost_usd"], 0)

    def test_reject_tampering(self):
        rows = load(OUT / "experiment028.jsonl")
        self.assertEqual(len(calls(rows, True)), 3584)
        for key in ["correct", "prediction", "prompt", "api_units"]:
            with self.assertRaises(AssertionError):
                calls([dict(rows[0], **{key: "bad"})] + rows[1:], True)

    def test_switch_examples(self):
        _, h, c = matrices(load(OUT / "experiment028.jsonl"))
        profiles = load(OUT / "experiment028-profiles.jsonl")
        prior, price = history()
        for r in load(OUT / "experiment028-results.jsonl"):
            g = [CLOUD.index(m) for m in r["candidates"]]
            for key, sign in [("first_better", 1), ("first_worse", -1)]:
                if r[key] is None:
                    continue
                t, v, *_ = decide(r[key], r["size"], profiles, h, c, prior, price)
                pick = select(g, v[r["policy"]], price)
                self.assertGreater(sign * (t[pick] - t[select(g, prior, price)]), 0)
