import unittest
from lab import BANK, OLD, LOCAL, CLOUD, cases, schedule, short, rank


class Transfer(unittest.TestCase):
    def test_holdout(self):
        self.assertEqual(len(set(c["fix"] for c in BANK)), 16)
        for c in BANK:
            self.assertNotIn(c["pr"], [p["pr"] for p in OLD])
            self.assertNotIn(c["expected"], [t for p in OLD for t in p["tests"]])
            self.assertEqual(len(set(map(short, c["tests"]))), 4)
            self.assertEqual(
                rank(c), rank(dict(c, expected="hidden", tests=c["tests"][::-1]))
            )

    def test_control(self):
        near, far = zip(*schedule())
        self.assertCountEqual(near, far)
        self.assertTrue(all(x != y for x, y in zip(near, far)))
        for m in LOCAL + CLOUD:
            jobs = cases(m)
            self.assertEqual(len(jobs), 192)
            for i in range(0, 192, 12):
                for j in range(4):
                    base = jobs[i + j]
                    self.assertIsNone(base["memory"])
                    for k in (4, 8):
                        self.assertEqual(base["options"], jobs[i + j + k]["options"])
                        self.assertTrue(
                            jobs[i + j + k]["memory"]["source"].startswith("B")
                        )
