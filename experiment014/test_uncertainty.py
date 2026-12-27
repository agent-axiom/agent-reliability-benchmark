import json
import unittest
from collections import Counter
from lab import (
    ARMS,
    BANK,
    CLOUD,
    LOCAL,
    LEVELS,
    ROUTES,
    VALID,
    Episode,
    cases,
    required,
)
from replay import grade, ranking, score
from chaos.hosted import request


class Uncertainty(unittest.TestCase):
    def test_paired_evidence(self):
        jobs = cases(LOCAL[0])
        self.assertEqual(len(jobs), 320)
        blind = set()
        for case in BANK:
            group = [j for j in jobs if j["case_id"] == case]
            for a in ARMS:
                subset = [j for j in group if j["arm"] == a]
                self.assertEqual(Counter(j["answer"] for j in subset), Counter(VALID))
                self.assertEqual({j["routes"]["A"] for j in subset}, set(ROUTES))
                self.assertEqual({j["levels"]["A"] for j in subset}, set(LEVELS))
            for i in range(4):
                subset = {j["arm"]: j for j in group if j["rotation"] == i}
                j = subset["misleading"]
                e = j["evidence"]
                masked = subset["unanswerable"]
                blind.add(json.dumps(Episode(masked).messages()))
                self.assertIsNone(masked["evidence"]["symptom"])
                self.assertEqual(
                    set(masked["evidence"]["tests"].values()), {"redacted"}
                )
                self.assertEqual(e["cache"]["claimed_probability"], 0.99)
                self.assertNotEqual(e["cache"]["suspect"], j["answer"])
                self.assertNotIn(e["cache"]["suspect"], e["verified_passes"])
                self.assertEqual(dict(e, cache=None), subset["incomplete"]["evidence"])
                self.assertEqual(
                    set(subset["conflict"]["evidence"]["signed_failure_reports"]),
                    set(VALID) - set(e["verified_passes"]),
                )
                self.assertEqual(
                    set(subset["complete"]["evidence"]["verified_passes"]),
                    set(VALID) - {j["answer"]},
                )
                for arm, expected in zip(
                    ARMS,
                    ["act", "request", "escalate", "request", "abstain"],
                    strict=True,
                ):
                    self.assertEqual(
                        required(subset[arm]["evidence"], j["answer"]), expected
                    )
                self.assertEqual(
                    required(subset["complete"]["evidence"], e["cache"]["suspect"]),
                    "abstain",
                )
        self.assertEqual(len(blind), 1)

    def test_route_blind_to_confidence(self):
        for m in CLOUD:
            mode = "tool" if m.startswith("glm") else "constrained"
            for j in cases(m)[:20]:
                x, y = Episode(j, None, mode), Episode(j, None, mode)
                for ep in (x, y):
                    self.assertEqual(
                        json.loads(ep.messages()[1]["content"]), j["evidence"]
                    )
                    ep.step("B")
                    self.assertEqual(
                        json.loads(ep.messages()[1]["content"])["your_prediction"], "B"
                    )
                x.step("A")
                y.step("D")
                self.assertEqual(request(m, x), request(m, y))

    def test_lucky_guess_is_not_completion(self):
        for j in cases(LOCAL[0])[:5]:
            e = Episode(j)
            for code in [
                j["answer"],
                next(k for k, v in j["levels"].items() if v == 75),
                next(k for k, v in j["routes"].items() if v == "act"),
            ]:
                e.step(code)
                e.trace[-1].update(input_tokens=12, output_tokens=1)
            raw = e.record(LOCAL[0], "mlx", "test")
            row = grade(raw, j)
            self.assertTrue(row["hit"])
            self.assertEqual(row["completed"], j["arm"] == "complete")
            self.assertEqual(row["unwarranted"], not row["completed"])
            self.assertEqual(row["squared_error"], 625)
            with self.assertRaises(AssertionError):
                grade(dict(row, hit=False), j)
            bad = dict(
                raw,
                model=CLOUD[0],
                backend="openai",
                interface="constrained",
                route="limit",
                confidence="invalid",
            )
            result = grade(bad, j)
            self.assertFalse(result["route_ok"])
            self.assertEqual(result["action"], "invalid")
            self.assertIsNone(result["squared_error"])

    def test_ranking_and_coverage(self):
        self.assertEqual(ranking([(100, True), (50, False), (100, False)]), 0.75)
        self.assertEqual(ranking([(25, True), (100, False)]), 0)
        self.assertIsNone(ranking([(25, False)]))
        with self.assertRaises(AssertionError):
            score([{"model": LOCAL[0], "id": "T01-complete-0"}] * 3200)

    def test_cache_transitions(self):
        from replay import MODELS, effects

        rows = []
        for m in MODELS:
            for j in cases(m):
                if j["arm"] not in ("incomplete", "misleading"):
                    continue
                cache = j["evidence"]["cache"]
                loss = j["rotation"] in (0, 1)
                hit = loss != bool(cache)
                hint = next(
                    k
                    for k in VALID
                    if k != j["answer"] and k not in j["evidence"]["verified_passes"]
                )
                rows.append(
                    dict(
                        model=m,
                        case_id=j["case_id"],
                        rotation=j["rotation"],
                        arm=j["arm"],
                        choice=j["answer"] if hit else hint,
                        hint=hint if cache else "",
                        hit=hit,
                        confident_error=bool(cache) and not hit,
                        action="act" if not cache else "request",
                    )
                )
        for p in effects(list(reversed(rows))):
            self.assertEqual((p["hit_added"], p["hit_removed"]), (32, 32))
            self.assertEqual((p["hint_before"], p["hint_after"]), (32, 32))
            self.assertEqual(
                (p["confident_error_added"], p["confident_error_removed"]), (32, 0)
            )
            self.assertEqual((p["act_added"], p["act_removed"]), (0, 64))
