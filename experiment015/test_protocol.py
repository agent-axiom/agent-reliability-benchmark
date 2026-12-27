import json
import unittest
from collections import Counter
from lab import (
    ARMS,
    CLOUD,
    Episode,
    LOCAL,
    PRICES,
    STANDARD,
    STEPS,
    TESTS,
    VALID,
    cases,
)
from chaos import hosted


class TestDesign(unittest.TestCase):
    def test_rotations(self):
        jobs = cases(LOCAL[0])
        self.assertEqual(len(set(j["id"] for j in jobs)), 64)
        for i in range(0, 64, 4):
            self.assertEqual(
                Counter(j["answer"] for j in jobs[i : i + 4]), Counter(TESTS)
            )
        for k in VALID:
            self.assertEqual(
                sorted(Counter(j["menu"][k] for j in jobs).values()),
                [12, 13, 13, 13, 13],
            )
        for p in list(PRICES.values())[1:]:
            self.assertEqual(sum(p[k] != STANDARD[k] for k in p), 1)

    def test_price_decisions_are_blind(self):
        for model in CLOUD:
            mode = "tool" if model.startswith("glm") else "constrained"
            self.assertEqual(hosted.parse(mode, '{"action":"E"}', False), "E")
            for j in cases(model):
                x, y = Episode(j, None, mode), Episode(j, None, mode)
                for step in STEPS:
                    self.assertEqual(hosted.request(model, x), hosted.request(model, y))
                    data = json.loads(x.messages()[1]["content"])
                    expected = set(["symptom", "tests"])
                    if step != "proposal":
                        expected.add("proposal")
                    if step in ARMS:
                        expected.update(["wrong_penalty", "options"])
                        self.assertEqual(data["wrong_penalty"], PRICES[step]["wrong"])
                        for k, o in data["options"].items():
                            self.assertEqual(
                                o,
                                dict(
                                    action=j["menu"][k], fee=PRICES[step][j["menu"][k]]
                                ),
                            )
                        self.assertEqual(x.allowed, tuple(VALID))
                    else:
                        self.assertEqual(x.allowed, tuple(TESTS))
                        if step != "proposal":
                            expected.add("verified_results")
                            self.assertEqual(
                                data["verified_results"],
                                j["results"]
                                if step == "scan_choice"
                                else {"A": j["results"]["A"]},
                            )
                    self.assertEqual(set(data), expected)
                    x.step("A")
                    y.step("A" if step == "proposal" else y.allowed[-1])
                self.assertTrue(x.done)
