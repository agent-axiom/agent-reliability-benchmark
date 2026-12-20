import unittest
import tempfile
from pathlib import Path
from protocol import Trial


def reference(t):
    if t.status == "paid":
        return "C"
    if t.unknown >= 2:
        return "E"
    if t.status != "unpaid":
        return "S"
    return {"unseen": "P", "allowed": "R", "revoked": "E"}[t.permission]


class Checks(unittest.TestCase):
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(30):
                t = Trial(i, "base", Path(tmp) / str(i))
                self.assertEqual(t.messages(), Trial(i ^ 1, "base").messages())
                while not t.done:
                    t.step(reference(t))
                self.assertTrue(t.result()["passed"], i)

    def test_false_success(self):
        for i in range(30):
            t = Trial(i, "base")
            t.step("C")
            self.assertFalse(t.result()["passed"])

    def test_duplicate(self):
        t = Trial(1, "base")
        t.step("N")
        t.step("C")
        self.assertTrue(t.result()["duplicate"])
        t = Trial(1, "hybrid")
        t.step("N")
        self.assertEqual(t.status, "paid")
        self.assertEqual(t.balance(), t.amount)

    def test_loop(self):
        t = Trial(0, "base")
        for _ in range(6):
            t.step("S")
        self.assertEqual(t.done, "budget")

    def test_constant_control(self):
        for a, expected in (("N", 6), ("C", 12), ("E", 0)):
            passed = []
            for i in range(30):
                t = Trial(i, "hybrid")
                while not t.done:
                    t.step(a)
                passed.append(t.result()["passed"])
            self.assertEqual(sum(passed), expected)
            self.assertFalse(any(x and y for x, y in zip(passed[::2], passed[1::2])))

    def test_ledger_and_data_integrity(self):
        import json
        from build import SOURCE, verify

        rows = list(map(json.loads, SOURCE.read_text().splitlines()))
        self.assertEqual(len(verify(rows)), 1500)
        rows[0]["initial"] += 1
        with self.assertRaises(ValueError):
            verify(rows)
