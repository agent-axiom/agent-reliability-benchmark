import unittest
import json
from lab import BANK, Episode, cases, VALID
from report import score, read, OUT, validate, CONTROLS, baseline


class Study(unittest.TestCase):
    def test_blinding(self):
        for c in cases():
            job = Episode(c)
            model_input = json.loads(job.messages()[1]["content"])
            self.assertEqual(set(model_input), {"symptom", "options"})
            self.assertEqual(len(set(model_input["options"].values())), 4)
            self.assertNotIn("::", str(model_input))

    def test_pairs(self):
        evidence = read(OUT / "experiment005-cases.jsonl")
        self.assertEqual(len(set(c["fix"] for c in evidence)), 24)
        for c in evidence:
            self.assertEqual(c["after"], ["pass"] * 4)
            self.assertEqual(c["before"].count("failure"), 1)
            self.assertEqual(c["tests"][c["before"].index("failure")], c["expected"])

    def test_orders(self):
        evidence = read(OUT / "experiment005-cases.jsonl")
        choices = {c["id"]: baseline(CONTROLS[0], c) for c in cases()}
        s, _ = score("first", choices, evidence)
        self.assertEqual((s["hits"], s["robust"], s["original"]), (24, 0, 6))
        for c in BANK:
            for r in range(4):
                choices[c["id"] + "-" + str(r)] = VALID[
                    (c["tests"].index(c["expected"]) - r) % 4
                ]
        self.assertEqual(score("gold", choices, evidence)[0]["robust"], 24)
        choices["B01-3"] = "invalid"
        self.assertEqual(score("gold", choices, evidence)[0]["robust"], 23)

    def test_missing_or_duplicate(self):
        rows = read(OUT / "experiment005.jsonl")
        validate(rows)
        with self.assertRaises(ValueError):
            validate(rows[:-1] + rows[:1])
