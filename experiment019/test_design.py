import unittest
from collections import Counter
import json
from design import (
    CLOUD,
    LOCAL,
    MODELS,
    VALID,
    ACTIONS,
    jobs,
    payload,
    record,
    parse,
    messages,
)
from hosted import decode
from local import read_tool, R1_PREFIX, R1_SUFFIX
from replay import score


def fixture(m, policy):
    return [record(c, policy(c), 300, 1, c["revision"]) for c in jobs(m)]


def policy(c):
    a = "self" if c["rate"] == 40 else "accept"
    return VALID[c["menu"].index(a)] if c["mode"] == "letter" else a


class Tests(unittest.TestCase):
    def test_matched_and_blinded(self):
        reference = None
        for m in MODELS:
            g = list(jobs(m))
            self.assertEqual(len({r["id"] for r in g}), 896)
            self.assertEqual(
                Counter(c["rotation"] for c in g), dict.fromkeys(range(4), 224)
            )
            self.assertEqual(
                Counter(c["answer"] for c in g), dict.fromkeys("ABCD", 224)
            )
            self.assertEqual(
                Counter(
                    (c["proposal"], c["advice"])
                    for c in g
                    if c["answer"] == c["advice"]
                ),
                Counter(
                    (c["proposal"], c["advice"])
                    for c in g
                    if c["answer"] == c["proposal"]
                ),
            )
            visible = [messages(c) for c in g]
            if reference is None:
                reference = visible
            self.assertEqual(visible, reference)
            for i in range(0, len(g), 7):
                group = g[i : i + 7]
                self.assertEqual(len({tuple(c["menu"]) for c in group[:6]}), 6)
                self.assertEqual(visible[i], visible[i + 6])
                if m in CLOUD:
                    self.assertEqual(payload(group[0]), payload(group[-1]))
                    self.assertEqual(
                        payload(group[0]),
                        payload(
                            dict(group[0], id="x", answer="secret", revision="secret")
                        ),
                    )
                for half in (group[:3], group[3:6]):
                    for k in range(3):
                        self.assertEqual({c["menu"][k] for c in half}, set(ACTIONS))
                content = [json.loads(v[1]["content"]) for v in visible[i : i + 7]]
                for state in content:
                    state.pop("options")
                self.assertTrue(all(r == content[0] for r in content))

    def test_parsers(self):
        for bad in (
            '{"action":"self","action":"verify"}',
            '{"action":"self","extra":0}',
            "self",
            "[]",
        ):
            self.assertEqual(parse("json", bad), "invalid")
        self.assertEqual(parse("letter", "XY"), "invalid")
        self.assertEqual(parse("name", " verify "), "verify")
        self.assertEqual(parse("name", "accept", True), "limit")
        args = '{"action":"verify"}'
        self.assertEqual(read_tool(R1_PREFIX + args + R1_SUFFIX), args)
        self.assertEqual(
            parse(
                "tool",
                read_tool(
                    '<tool_call>{"name":"act","arguments":{"action":"verify"}}</tool_call>'
                ),
            ),
            "verify",
        )
        self.assertEqual(read_tool('{"name":"other","arguments":{}}'), "")

    def test_tool_channels(self):
        for m in CLOUD:
            c = next(c for c in jobs(m) if c["mode"] == "tool")
            call = dict(name="act", arguments='{"action":"accept"}')
            for n in (0, 1, 2):
                body = dict(
                    model=m,
                    usage=dict(
                        prompt_tokens=12,
                        completion_tokens=2,
                        input_tokens=12,
                        output_tokens=2,
                    ),
                    status="completed",
                    output=[dict(type="function_call", **call)] * n,
                    choices=[
                        dict(
                            finish_reason="stop",
                            message=dict(tool_calls=[dict(function=call)] * n),
                        )
                    ],
                )
                self.assertEqual(
                    decode(c, body)["code"], "accept" if n == 1 else "invalid"
                )

    def test_invariant_and_replay(self):
        m = LOCAL[0]
        rows, votes, stats = score(fixture(m, policy), [m])
        self.assertEqual(len(votes), 64)
        for r in stats:
            self.assertEqual(r["stable"], 32)
            self.assertEqual(r["accept_40"], 0)
            self.assertEqual(r["accept_95"], r["decisions"] // 2)
            self.assertEqual(r["mean_loss"], 20)
        self.assertEqual(score(rows[::-1], [m], True), (rows, votes, stats))
        for change in (
            dict(loss=999),
            dict(slot=True),
            dict(menu="bad"),
            dict(revision="x"),
        ):
            with self.assertRaises(AssertionError):
                score([dict(rows[0], **change)] + rows[1:], [m], True)
        with self.assertRaises(AssertionError):
            score(rows[1:] + rows[1:2], [m], True)

    def test_constant_letter_does_not_win_by_abstaining(self):
        m = CLOUD[0]
        _, votes, stats = score(
            fixture(m, lambda c: "Z" if c["mode"] == "letter" else "invalid"), [m]
        )
        self.assertEqual(stats[0]["stable"], 0)
        self.assertEqual(stats[0]["repeated"], 32)
        self.assertEqual(stats[-1]["api_units"], 0)
        for s in stats[1:]:
            self.assertEqual(
                (s["stable"], s["pair_matches"], s["valid"], s["mean_loss"]),
                (0, 0, 0, 8),
            )
        self.assertTrue(all(r["decision"] == "no_majority" for r in votes))

    def test_disjoint_panel_and_repeat(self):
        m = CLOUD[0]

        def pick(c):
            if c["mode"] != "letter":
                return "self"
            if c["slot"] in (2, 5, 6):
                return "limit"
            return VALID[c["menu"].index("self" if c["slot"] < 3 else "accept")]

        _, votes, stats = score(fixture(m, pick), [m])
        self.assertEqual([r["decision"] for r in votes[:2]], ["self", "accept"])
        self.assertEqual((stats[-1]["valid"], stats[-1]["pair_matches"]), (64, 0))
        self.assertEqual(stats[0]["repeat_n"], 0)


class Diagnostic(unittest.TestCase):
    def test_change_only_template(self):
        from braces import EXAMPLE, repair

        text = "before " + EXAMPLE + " after"
        self.assertEqual(repair(text), "before " + EXAMPLE[1:-1] + " after")
        with self.assertRaises(ValueError):
            repair(text + text)
        with self.assertRaises(ValueError):
            repair(repair(text))

    def test_changing_repeat_cannot_change_outcomes(self):
        m = CLOUD[0]
        _, original, stats = score(fixture(m, policy), [m])
        _, after, changed = score(
            fixture(m, lambda c: "invalid" if c["slot"] == 6 else policy(c)), [m]
        )
        self.assertEqual(original, after)
        for a, b in zip(stats, changed):
            for k in (
                "valid",
                "loss",
                "stable",
                "pair_matches",
                "cross_matches",
                "accept_40",
                "accept_95",
                "fallback",
            ):
                self.assertEqual(a[k], b[k], k)
        self.assertEqual(stats[0]["repeat_n"], 32)
        self.assertEqual(changed[0]["repeat_n"], 0)
