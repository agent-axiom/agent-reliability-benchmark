import json
import unittest
from collections import Counter
from copy import deepcopy
from lab import CLOUD, LOCAL, RATES, Episode, cases
from chaos import hosted


class Design(unittest.TestCase):
    def test_complete_balanced_grid(self):
        for m in CLOUD + LOCAL:
            g = cases(m)
            self.assertEqual(len(g), 544)
            self.assertEqual(len({c["id"] for c in g}), 544)
            self.assertEqual(
                Counter(c["rotation"] for c in g[::17]), {i: 8 for i in range(4)}
            )
            self.assertEqual(
                Counter(c["answer"] for c in g[::17]), {k: 8 for k in "ABCD"}
            )
            self.assertEqual(
                sorted(Counter(tuple(c["menu"].values()) for c in g[::17]).values()),
                [10, 11, 11],
            )
            for start in range(0, 544, 17):
                b = g[start : start + 17]
                self.assertEqual(
                    len(
                        {
                            (c["case_id"], c["rotation"], tuple(c["menu"].items()))
                            for c in b
                        }
                    ),
                    1,
                )
                for p in RATES:
                    cells = [c for c in b if c["rate"] == p]
                    self.assertEqual(sum(c["weight"] for c in cells), 300)
                    self.assertTrue(all(c["weight"] > 0 for c in cells))
                    self.assertEqual(
                        sum(c["weight"] for c in cells if c["answer"] == c["advice"]),
                        3 * p,
                    )
                    self.assertEqual(
                        len(set(c["advice"] for c in cells)), 1 if p == 100 else 4
                    )
                    if p != 100:
                        self.assertEqual(
                            sum(c["source"]["proposal"] != c["advice"] for c in cells),
                            3,
                        )

    def test_blinding_and_identical_inputs(self):
        for m in CLOUD:
            mode = "tool" if m.startswith("glm") else "constrained"
            jobs = cases(m)
            for c in jobs:
                altered = deepcopy(c)
                altered.update(
                    id="secret",
                    weight="secret",
                    answer="secret",
                    results="secret",
                    rotation="secret",
                )
                altered["source"].update(
                    answer="secret",
                    probe_choice="secret",
                    action="secret",
                    scan_choice="secret",
                )
                raw = hosted.request(m, Episode(c, None, mode))
                self.assertEqual(raw, hosted.request(m, Episode(altered, None, mode)))
                self.assertNotIn(b"secret", raw)
            for start in range(0, len(jobs), 17):
                b = jobs[start : start + 17]
                for high, low in zip(b[1:5], b[-4:], strict=True):
                    a = json.loads(Episode(high).messages()[1]["content"])
                    z = json.loads(Episode(low).messages()[1]["content"])
                    self.assertEqual(a.pop("expert_accuracy_percent"), 95)
                    self.assertEqual(z.pop("expert_accuracy_percent"), 40)
                    self.assertEqual(a, z)

    def test_codes_and_terminal_state(self):
        e = Episode(cases(CLOUD[0])[0])
        for code in e.allowed:
            self.assertEqual(
                hosted.parse("tool", json.dumps(dict(action=code)), False), code
            )
        self.assertEqual(hosted.parse("tool", '{"action":"A"}', False), "invalid")
        self.assertEqual(hosted.parse("tool", '{"action":"X"}', True), "limit")
        with self.assertRaises(ValueError):
            e.step("A")
        e.step("Z")
        self.assertTrue(e.done)
        with self.assertRaises(ValueError):
            e.step("Z")
