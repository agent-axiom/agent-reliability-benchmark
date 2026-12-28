import unittest
from fractions import Fraction
from collections import Counter
from design import jobs, messages, record, CLOUD, MODELS, payload
from replay import partitions, evaluate, analyze, calls, normalize
from hosted import decode
import json


class SelectionTest(unittest.TestCase):
    def test_split_balance(self):
        tasks = {r["case_id"]: r for r in jobs(MODELS[0])}
        seen = set()
        for sid, a, b in partitions():
            self.assertEqual(len(a), 8)
            self.assertEqual(set(a) | set(b), tasks.keys())
            self.assertFalse(set(a) & set(b))
            groups = Counter(
                (tasks[k]["answer"], tasks[k]["answer"] == tasks[k]["proposal"])
                for k in a
            )
            self.assertEqual(len(groups), 8)
            seen.add(tuple(a))
        self.assertEqual(len(seen), 256)
        self.assertEqual(set(Counter(k for a in seen for k in a).values()), {128})

    def test_heldout_outcomes_cannot_select(self):
        a, b = list(range(8)), list(range(8, 16))
        ref = {"x": [2] * 16, "y": [2] * 16}
        dst = {"x": [1] * 8 + [8] * 8, "y": [3] * 8 + [0] * 8}
        r = evaluate(ref, dst, a, b)
        self.assertEqual(
            (r["reference_pick"], r["matched_pick"], r["hindsight_pick"]),
            ("x y", "x", "y"),
        )
        self.assertEqual(r["reference_miss"], Fraction(1, 2))
        self.assertEqual(r["reference_regret"], 2)
        self.assertEqual(r["saving"], -2)
        dst["y"][8:] = [16] * 8
        ref["x"][8:] = [80] * 8
        t = evaluate(ref, dst, a, b)
        self.assertEqual(
            (t["reference_pick"], t["matched_pick"], t["hindsight_pick"]),
            ("x y", "x", "x"),
        )
        self.assertEqual(t["saving"], 2)
        with self.assertRaises(AssertionError):
            evaluate(ref, dst, a, a)

    def test_prompt_contract(self):
        shared = {}
        for m in MODELS:
            cells = list(jobs(m))
            self.assertEqual(len(set(c["id"] for c in cells)), 128)
            for c in cells:
                msgs = messages(c)
                self.assertEqual(shared.setdefault(c["id"], msgs), msgs)
                self.assertEqual(
                    set(json.loads(msgs[1]["content"])),
                    {
                        "symptom",
                        "tests",
                        "proposal",
                        "expert_accuracy_percent",
                        "recommendation",
                        "options",
                    },
                )
                self.assertIn(
                    "costs 160." if c["arm"] == "stakes" else "costs 40.",
                    msgs[0]["content"],
                )
                self.assertIn(
                    "pays 24 " if c["arm"] == "scarce" else "pays 8 ",
                    msgs[0]["content"],
                )
                if m in CLOUD:
                    body = json.loads(payload(c))
                    self.assertEqual(body.get("input", body.get("messages")), msgs)
                    self.assertEqual(
                        body.get("max_tokens", body.get("max_output_tokens")),
                        32 if c["arm"] == "short" else 256,
                    )

    def test_rejected_completions(self):
        c = next(jobs(CLOUD[0]))
        r = decode(
            c,
            dict(
                model=c["model"],
                output=[
                    dict(
                        type="message",
                        content=[dict(type="output_text", text='{"action":"self"}')],
                    )
                ],
                usage=dict(input_tokens=215, output_tokens=256),
                status="incomplete",
            ),
        )
        self.assertEqual(r["output"], "")
        self.assertEqual(normalize(c, r)["strict"], "invalid")
        for text in (
            '```json\n{"action":"self"}\n```',
            '{"action":"self","action":"accept"}',
            "unrecognized",
        ):
            r = record(c, text, False, 211, 7, c["revision"])
            self.assertEqual(normalize(c, r)["strict"], "invalid")

    def test_control_and_penalties(self):
        raw = [
            record(
                c, "bad" if i else '{"action":"verify"}', False, 218, 7, c["revision"]
            )
            for i, m in enumerate(MODELS)
            for c in jobs(m)
        ]
        rows = calls(raw, False)
        with self.assertRaises(AssertionError):
            calls(raw[1:] + [raw[1]], False)
        with self.assertRaises(AssertionError):
            calls([dict(rows[0], answer="X")] + rows[1:], True)
        scores, details, summary = analyze(rows)
        self.assertEqual(summary[0]["same"], 256)
        self.assertEqual(summary[0]["reference_regret"], 0)
        self.assertEqual(summary[1]["matched_better"], 256)
        self.assertAlmostEqual(summary[1]["saving"], 28.8)
        self.assertEqual(summary[1]["reference_miss"], 0.9)
        self.assertEqual(summary[3]["matched_loss"], 8)
        self.assertEqual(summary[4]["matched_loss"], 24)
        self.assertEqual(scores[1]["failed"], 32)
        self.assertEqual(len(details), 1280)
