import json
import unittest

from lab import ACTIONS, CLOUD, MODELS, Episode, cases
from chaos.hosted import request
from replay import score
from rotation import menu_cases
from stability import replay_menu
from test_replay import fixture


class Stability(unittest.TestCase):
    def test_only_options_change(self):
        for m in MODELS:
            base = {c["id"]: c for c in cases(m)}
            cells = menu_cases(m)
            self.assertTrue(set(base).isdisjoint(c["id"] for c in cells))
            for start in range(0, len(cells), 3):
                group = cells[start : start + 3]
                orig = base[group[0]["base_id"]]
                self.assertNotEqual(orig["advice"], orig["source"]["proposal"])
                self.assertIn(orig["rate"], (40, 95))
                for option in "XYZ":
                    self.assertEqual({c["menu"][option] for c in group}, set(ACTIONS))
                mode = orig["source"]["interface"]
                a = Episode(orig, None, mode)
                for i, c in enumerate(group):
                    self.assertEqual(c["offset"], i)
                    self.assertEqual(c["base_id"], orig["id"])
                    values = list(orig["menu"].values())
                    self.assertEqual(list(c["menu"].values()), values[i:] + values[:i])
                    b = Episode(c, None, mode)
                    user = json.loads(b.messages()[1]["content"])
                    user["options"] = orig["menu"]
                    self.assertEqual(user, json.loads(a.messages()[1]["content"]))
                    self.assertEqual(a.messages()[0], b.messages()[0])
                    if i == 0:
                        self.assertEqual(a.messages(), b.messages())
                        if m in CLOUD:
                            self.assertEqual(request(m, a), request(m, b))

    def setUp(self):
        self.model = CLOUD[0]
        self.primary, _, _ = score(
            [fixture(self.model, c, "self") for c in cases(self.model)], [self.model]
        )
        self.menu = menu_cases(self.model)

    def run_policy(self, policy):
        rows = [fixture(self.model, c, policy(c)) for c in self.menu]
        result, [s] = replay_menu(self.primary, rows, [self.model])
        return result, s

    def test_action_vs_letter(self):
        rows, s = self.run_policy(lambda c: "accept" if c["rate"] == 95 else "self")
        self.assertEqual((s["same_action"], s["same_letter"], s["mixed"]), (192, 0, 0))
        self.assertEqual(
            (s["repeat_matches"], s["shift1_matches"], s["shift2_matches"]),
            (96, 96, 96),
        )
        self.assertEqual(
            (s["menu_toward"], s["menu_away"], s["complete_conflicts"]), (288, 0, 96)
        )
        self.assertEqual(
            replay_menu(self.primary, rows[::-1], [self.model], published=True),
            (rows, [s]),
        )
        _, s = self.run_policy(lambda c: "Z")
        self.assertEqual((s["same_action"], s["same_letter"], s["mixed"]), (0, 192, 0))
        _, s = self.run_policy(
            lambda c: (
                "self" if c["rate"] == 40 else "accept" if c["offset"] == 1 else "self"
            )
        )
        self.assertEqual((s["same_action"], s["mixed"], s["menu_toward"]), (96, 96, 96))

    def test_exclusions_and_cancelling_switches(self):
        _, s = self.run_policy(
            lambda c: (
                "accept" if (c["rate"], c["offset"]) in [(40, 1), (95, 2)] else "self"
            )
        )
        self.assertEqual(
            (s["menu_toward"], s["menu_away"], s["opposite_switches"]), (96, 96, 96)
        )
        for i in (0, 1, 2):
            _, s = self.run_policy(lambda c: "limit" if c is self.menu[i] else "self")
            self.assertEqual(
                (s["same_action"], s["quartets"], s["complete_conflicts"]),
                (191, 191, 95),
            )
            self.assertEqual(s["repeat_matches"], 191 if i == 0 else 192)
        row = next(r for r in self.primary if r["id"] == self.menu[0]["base_id"])
        row["invalid"] = True
        _, s = self.run_policy(lambda c: "self")
        self.assertEqual(
            (s["valid_triples"], s["quartets"], s["repeat_pairs"]), (192, 191, 191)
        )

    def test_corruption(self):
        rows, _ = self.run_policy(lambda c: "self")
        for bad in (
            rows[1],
            dict(rows[0], option_X="bad"),
            dict(rows[0], action="accept"),
            dict(rows[0], offset=False),
            dict(rows[0], private="abc"),
        ):
            with self.assertRaises(AssertionError):
                replay_menu(
                    self.primary, [bad] + rows[1:], [self.model], published=True
                )
        self.primary[0]["api_units"] = 5 * 10**8
        with self.assertRaises(AssertionError):
            replay_menu(self.primary, rows, [self.model], published=True)
