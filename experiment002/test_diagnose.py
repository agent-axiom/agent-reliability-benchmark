import json
import unittest
from diagnose import SOURCE, diagnose, VALID
from protocol import Trial
from test_crash import reference


def succeeds(case, arm, prefix):
    t = Trial(case, arm)
    for a in prefix:
        t.step(a)
    while not t.done:
        t.step(reference(t))
    return t.result()["passed"]


class Diagnostics(unittest.TestCase):
    def test_against_shortest_policy(self):
        # Independently try the observation-only policy after each candidate.
        for row in map(json.loads, SOURCE.read_text().splitlines()):
            d = diagnose(row)
            prefix = []
            for i, s in enumerate(row["trace"], 1):
                if i == d["turn"]:
                    viable = [
                        a
                        for a in VALID
                        if succeeds(row["case"], row["arm"], prefix + [a])
                    ]
                    self.assertEqual(viable, d["alternatives"].split())
                    self.assertNotIn(s["proposal"], viable)
                    self.assertTrue(viable)
                    break
                prefix.append(s["proposal"])
                self.assertTrue(succeeds(row["case"], row["arm"], prefix))
            self.assertEqual(row["passed"], d["turn"] is None)
