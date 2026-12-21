import unittest
from lab import cases, pair, menu, releases, target, ACTIONS
from report import score, CONTROLS, validate, read, OUT


class Releases(unittest.TestCase):
    def test_mutations(self):
        for name, _ in releases():
            hits = []
            for c in cases():
                p = pair(c, target(c), name)
                self.assertFalse(p["existing"])
                if p["new"]:
                    hits.append(c["id"])
            self.assertEqual(
                hits,
                []
                if name.startswith("safe-")
                else [name + "-" + str(r) for r in (0, 1, 3, 5)],
            )

    def test_safe(self):
        for name, _ in releases()[10:]:
            for c in cases():
                for a in ACTIONS:
                    self.assertFalse(pair(c, a, name)["new"])

    def test_controls(self):
        for m, n in zip(CONTROLS, (10, 10, 6)):
            stats, _ = score(m, [])
            self.assertEqual(
                (stats["caught"], stats["false_blocks"], stats["snapshot_false"]),
                (n, 0, 10),
            )

    def test_rotation(self):
        self.assertEqual(len({tuple(menu(c).items()) for c in cases()}), 4)
        rows = read(OUT / "experiment004.jsonl")
        validate(rows)
        with self.assertRaises(ValueError):
            validate(rows[:-1] + rows[:1])

    def test_existing(self):
        p = pair(cases()[0], "force", "lost_ack-web")
        self.assertEqual(p["existing"], ["duplicate"])
        self.assertEqual(p["new"], [])
