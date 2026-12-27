import unittest
from lab import CLOUD, LOCAL, ARMS, POLICIES, STEPS, Episode, cases
from replay import MODELS, grade, score, add_baselines, summarize, read, ROOT, USD
from cloud.protocol import RATES


def fixture(m, j, actions=POLICIES):
    mode = "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    backend = "mlx" if m in LOCAL else RATES[m].provider
    e = Episode(j, None, mode)
    pick = {v: k for k, v in j["menu"].items()}
    wrong = next(t for t in j["tests"] if t != j["answer"])
    for code in (wrong, *(pick.get(a, a) for a in actions), j["answer"], wrong):
        e.step(code)
        e.trace[-1].update(input_tokens=10, output_tokens=1)
    return e.record(m, backend, "test")


class Scoring(unittest.TestCase):
    def test_paths_and_api_cost(self):
        m = CLOUD[1]
        j = cases(m)[0]
        rows = grade(fixture(m, j), j)
        self.assertEqual([r["arm"] for r in rows], list(ARMS))
        self.assertEqual([r["loss"] for r in rows], [40, 2, 41, 1, 1])
        self.assertEqual(
            [r["correct"] for r in rows], [False, True, False, True, False]
        )
        self.assertEqual([r["wrong"] for r in rows], [True, False, True, False, False])
        self.assertEqual([r["oracle_loss"] for r in rows], [2, 2, 2, 1, 1])
        self.assertEqual([r["regret"] for r in rows], [38, 0, 39, 0, 0])
        self.assertEqual(
            sum(r["api_units"] for r in rows), len(STEPS) * RATES[m].price(10, 1)
        )
        self.assertLess(sum(r["api_units"] for r in rows), USD)
        for r in rows:
            self.assertEqual(r["loss"], r[r["action"] + "_loss"])

    def test_invalid_branches_and_fallback(self):
        m = CLOUD[-1]
        j = cases(m)[0]
        raw = fixture(m, j, ["limit", "probe", "scan", "submit", "review"])
        raw.update(proposal="invalid", probe_choice="limit")
        rows = grade(raw, j)
        self.assertEqual([r["loss"] for r in rows], [40, 6, 41, 40, 12])
        self.assertEqual(rows[-1]["correct"], True)
        e = Episode(j)
        e.step("invalid")
        for _ in ARMS:
            self.assertIn("Probe checks A", e.messages()[1]["content"])
            e.step("A")
        import json

        self.assertEqual(
            json.loads(e.messages()[1]["content"])["verified_results"],
            {"A": j["results"]["A"]},
        )

    def test_held_out_and_defer(self):
        m = LOCAL[0]
        g = [grade(fixture(m, j, ["defer"] * 5), j)[0] for j in cases(m)]
        for r in g:
            r["submit_loss"] = 40 if r["case_id"] == "T01" else 2
        add_baselines(g)
        self.assertEqual(
            {r["baseline"] for r in g if r["case_id"] == "T01"}, {"submit"}
        )
        self.assertEqual({r["baseline"] for r in g if r["case_id"] != "T01"}, {"probe"})
        s = summarize(g)
        self.assertEqual(
            (s["correct"], s["wrong"], s["loss"], s["loss_per_correct"]),
            (0, 0, 640, None),
        )

    def test_round_trip_and_tamper_detection(self):
        revs = {
            r["model"]: r["revision"]
            for r in read(ROOT / "docs/lab/uncertainty/experiment014.jsonl")
        }
        raw = [dict(fixture(m, j), revision=revs[m]) for m in MODELS for j in cases(m)]
        rows, scores, pairs = score(list(reversed(raw)))
        self.assertEqual((len(rows), len(scores), len(pairs)), (3200, 50, 10))
        self.assertEqual(pairs[0]["low_risk_away"], 64)
        self.assertEqual(pairs[0]["discount_review_toward"], 64)
        self.assertEqual(score(rows, published=True), (rows, scores, pairs))
        for k, v in [
            ("proposal", "invalid"),
            ("baseline_loss", -1),
            ("loss", 0),
            ("api_units", 1000000),
        ]:
            changed = rows.copy()
            changed[1] = dict(rows[1], **{k: v})
            with self.assertRaises(AssertionError):
                score(changed, published=True)
        with self.assertRaises(AssertionError):
            score(rows[1:] + [rows[1]], published=True)

    def test_reassignment_compares_same_letter_mapping_only(self):
        from report import shuffled

        common = dict(
            model="example", arm="standard", case_id="T01", rotation=0, penalty=40
        )
        g = [
            dict(common, action="submit", submit_loss=0, scan_loss=8),
            dict(
                common,
                case_id="T02",
                rotation=1,
                action="scan",
                submit_loss=40,
                scan_loss=8,
            ),
            dict(common, rotation=1, action="invalid", submit_loss=0, scan_loss=48),
        ]
        self.assertEqual(shuffled(g), 68)
