import json
import unittest
from design import MODELS, CLOUD, ARMS, jobs, messages, payload, parse, record
from hosted import decode
from replay import normalize, compare, calls, analyze


class AuditTest(unittest.TestCase):
    def test_same_inputs_and_repeat(self):
        ref = {}
        for m in MODELS:
            tasks = list(jobs(m))
            self.assertEqual(len({c["id"] for c in tasks}), 160)
            for i in range(0, 160, 5):
                a = {c["arm"]: c for c in tasks[i : i + 5]}
                self.assertEqual(set(a), set(ARMS))
                for c in a.values():
                    msgs = messages(c)
                    self.assertEqual(ref.setdefault(c["id"], msgs), msgs)
                    self.assertEqual(
                        set(json.loads(msgs[1]["content"])),
                        {
                            "options",
                            "proposal",
                            "recommendation",
                            "tests",
                            "expert_accuracy_percent",
                            "symptom",
                        },
                    )
                    self.assertEqual(msgs[1], messages(a["plain256"])[1])
                    if m in CLOUD:
                        body = json.loads(payload(c))
                        self.assertEqual(
                            body.get("max_tokens", body.get("max_output_tokens")),
                            c["cap"],
                        )
                self.assertEqual(messages(a["plain256"]), messages(a["plain32"]))
                self.assertNotEqual(messages(a["hint256"]), messages(a["plain256"]))
                if m in CLOUD:
                    self.assertEqual(payload(a["repeat"]), payload(a["plain256"]))

    def test_parser_boundary(self):
        valid = '{"action":"accept"}'
        for s in (valid, "  " + valid + "\n"):
            self.assertEqual(parse(s, False), "accept")
        for s in ("accept", "```json\n" + valid + "\n```"):
            self.assertEqual(parse(s, False), "invalid")
            self.assertEqual(parse(s, True), "accept")
        for s in (
            '{"action":"self","action":"accept"}',
            '{"action":["accept"]}',
            valid + valid,
            valid + " more",
            '{"action":"verify","other":0}',
            "self accept",
            "ACCEPT",
        ):
            self.assertEqual(parse(s, True), "invalid")

    def test_incomplete_and_budget(self):
        c = next(jobs(CLOUD[0]))
        for status, y in (("incomplete", 256), ("completed", 257)):
            r = decode(
                c,
                dict(
                    model=c["model"],
                    output=[
                        dict(
                            type="message",
                            content=[
                                dict(type="output_text", text='{"action":"self"}')
                            ],
                        )
                    ],
                    usage=dict(input_tokens=123, output_tokens=y),
                    status=status,
                ),
            )
            self.assertEqual(r["status"], "limit")
            self.assertEqual(r["output"], "")
            self.assertEqual(normalize(c, r)["api_units"], 123 * 10 + y * 50)
        c = next(jobs(CLOUD[-1]))
        r = decode(
            c,
            dict(
                model=c["model"],
                choices=[dict(finish_reason="length", message={"content": None})],
                usage=dict(prompt_tokens=250, completion_tokens=256),
            ),
        )
        self.assertEqual(normalize(c, r)["compatible"], "invalid")

    def test_reversals(self):
        def make(t):
            return [dict(model=i, total=v) for i, v in enumerate(t)]

        counts = compare(make([1, 1, 2, 3]), make([3, 1, 2, 2]))
        self.assertEqual(
            counts, dict(reversed=2, same=2, tied_both=0, new_tie=1, split_tie=1)
        )

    def test_forced_checks_ties_and_omissions(self):
        raw = [
            record(
                c,
                '{"action":"verify"}' if m == MODELS[0] else "unusable",
                False,
                200,
                4,
                c["revision"],
            )
            for m in MODELS
            for c in jobs(m)
        ]
        rows = calls(raw, False)
        self.assertTrue(all(r["output"] != "unusable" for r in rows))
        scores, comp = analyze(rows)
        self.assertEqual([r["rank"] for r in scores[:20]], [1] * 11 + [2] * 9)
        self.assertEqual([r["mean_loss"] for r in scores[:20]], [8] * 11 + [40] * 9)
        self.assertEqual([r["split_tie"] for r in comp[17:]], [9] * 16)
        self.assertEqual(scores[0]["verified"], 32)
        self.assertEqual(scores[1]["failed"], 32)
        with self.assertRaises(AssertionError):
            calls(raw[:-1] + [raw[0]], False)
        with self.assertRaises(AssertionError):
            calls([dict(rows[0], answer="U")] + rows[1:], True)
        with self.assertRaises(AssertionError):
            calls([dict(rows[0], output='{"action":"self"}')] + rows[1:], True)
