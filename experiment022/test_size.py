import hashlib
import unittest
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import validate, split, compare, threshold, SIZES, calls, load, OUT  # noqa: E402
from design import cases, MODELS, jobs, messages, record  # noqa: E402


class SizeTests(unittest.TestCase):
    def test_blocks(self):
        self.assertEqual(
            hashlib.sha256(
                (OUT / "experiment022-cases.jsonl").read_bytes()
            ).hexdigest(),
            "abf0094a70e52bbc7784b9d408dba76481fc8cc10705f2ee98ea52dac1e5d308",
        )
        bank = cases()
        validate(bank)
        for seed in (0, 1, 100, 4095):
            train, hold = split(bank, seed)
            self.assertEqual(sorted(train + hold), list(range(128)))
            self.assertEqual(len(hold), 32)
            self.assertTrue(
                {x for i in train for x in bank[i]["choices"]}.isdisjoint(
                    x for i in hold for x in bank[i]["choices"]
                )
            )
            for n in SIZES:
                self.assertEqual(
                    sorted(Counter(bank[i]["repo"] for i in train[:n]).values()),
                    [n // 4] * 4,
                )

    def test_ties(self):
        row, leaders = compare(
            [4, 4, 4, 0, 1, 2, 2, 2, 2, 2], [29, 30, 31, 31, 28, 25, 23, 22, 24, 21]
        )
        self.assertEqual(leaders, [0, 1, 2])
        self.assertEqual(row["near"], 2 / 3)
        self.assertEqual(row["exact"], 1 / 3)
        self.assertEqual(row["regret_pp"], 3.125)
        self.assertEqual(row["uniform"], 0.3)
        self.assertEqual(
            threshold(
                [dict(near=n, size=i) for i, n in enumerate([0.93, 0.89, 0.9, 0.91])]
            ),
            "2",
        )
        self.assertEqual(threshold([dict(near=0.89, size=96)]), "Not reached")

    def test_menus_and_limits(self):
        jobs0 = list(jobs(MODELS[0]))
        for x, y in zip(jobs0[::2], jobs0[1::2]):
            a, b = sorted((x, y), key=lambda c: c["arm"])
            self.assertEqual(a["tests"][1:] + a["tests"][:1], b["tests"])
            self.assertNotEqual(a["answer"], b["answer"])
            self.assertNotIn(a["case_id"], messages(a)[1]["content"])
        for s, stop in [("A.", False), ("A", True), ("A or B", False), ("", False)]:
            self.assertEqual(record(a, s, stop, 20, 1, "x")["output"], "")
        self.assertEqual(record(a, " B\n", False, 20, 1, "x")["output"], "B")

    def test_tampering(self):
        rows = load(OUT / "experiment022.jsonl")
        with self.assertRaises((AssertionError, ValueError)):
            calls(rows[:-1], True)
        for key, value in [
            ("correct", not rows[0]["correct"]),
            ("prompt", "x"),
            ("revision", "bad"),
            ("input_tokens", 0),
        ]:
            with self.assertRaises(AssertionError):
                calls([dict(rows[0], **{key: value})] + rows[1:], True)
