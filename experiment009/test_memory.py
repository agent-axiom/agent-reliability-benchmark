import unittest
from lab import Episode, cases, LOCAL, CLOUD, VALID
from experiment008.lab import cases as prior, Episode as Original


class Gates(unittest.TestCase):
    def test_routing(self):
        for m in CLOUD + LOCAL:
            refs = {x["id"]: x for x in prior(m)}
            jobs = cases(m)
            self.assertEqual(len(jobs), 320)
            self.assertEqual(
                sum(
                    bool(Episode(j).c["memory"])
                    for j in jobs
                    if j["arm"] == "threshold"
                ),
                20,
            )
            for j in jobs:
                for choice in [*VALID, "invalid"] if j["arm"] == "agent" else [""]:
                    ep = Episode(j)
                    if choice:
                        first = ep.messages()[1]["content"]
                        self.assertNotIn('verified":', first)
                        self.assertNotIn('options":', first)
                        ep.step(choice)
                        self.assertFalse(ep.done)
                    route = "near" if ep.c["memory"] else "cold"
                    ref = refs[j["id"].replace(j["arm"], route)]
                    self.assertEqual(ep.messages(), Original(ref).messages())
                    ep.step("A")
                    self.assertTrue(ep.done)

    def test_balanced_labels(self):
        jobs = [x for x in cases(LOCAL[0]) if x["arm"] == "agent"][:4]
        for choice in (*VALID, "limit"):
            eps = [Episode(j) for j in jobs]
            for ep in eps:
                ep.step(choice)
            self.assertEqual(
                sum(bool(e.c["memory"]) for e in eps),
                2 if choice in tuple(VALID) else 0,
            )
