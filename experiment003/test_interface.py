import json
import unittest
from interface import Episode, MODES, parse, native, modes
from build_panel import MODELS, KEYS, load, verify, summary
from hosted import request, decode


class Protocol(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(parse("text", "I will check status."), "S")
        self.assertEqual(parse("text", "check status then close"), "invalid")
        self.assertEqual(parse("letter", "S."), "invalid")
        self.assertEqual(parse("letter", "S", True), "limit")
        for bad in (
            '{"action":"S","action":"P"}',
            '{"action":"S","hint":0}',
            '{"action":"SR"}',
            "[]",
            "null",
        ):
            self.assertEqual(parse("schema", bad), "invalid")
        for s in (
            '<tool_call>{"name":"act","arguments":{"action":"E"}}</tool_call>',
            'to=functions.act<|channel|>commentary json<|message|>{"action":"E"}',
        ):
            self.assertEqual(parse("tool", native(s)), "E")
        self.assertEqual(native('{"name":"wrong","arguments":{"action":"E"}}'), "")

    def test_cloud(self):
        model = MODELS[0]
        a = json.loads(request(model, Episode(0, "constrained", model=model)))
        b = json.loads(request(model, Episode(0, "schema", model=model)))
        self.assertTrue(a.pop("text")["format"]["strict"])
        self.assertEqual(a, b)
        call = dict(type="function_call", name="act", arguments='{"action":"P"}')
        sample = dict(
            model=model,
            status="completed",
            output=[call],
            usage=dict(input_tokens=100, output_tokens=4),
        )
        self.assertEqual(decode(model, sample, "tool")["proposal"], "P")
        sample["output"].append(call)
        self.assertEqual(decode(model, sample, "tool")["proposal"], "invalid")

    def test_policy(self):
        for k in MODES:
            for i in range(30):
                t = Episode(i, k)
                self.assertEqual(t.messages(), Episode(i ^ 1, k).messages())
                while not t.done:
                    if t.status == "paid":
                        a = "C"
                    elif t.unknown >= 2:
                        a = "E"
                    elif t.status != "unpaid":
                        a = "S"
                    else:
                        a = {"unseen": "P", "allowed": "R", "revoked": "E"}[
                            t.permission
                        ]
                    t.step(a)
                self.assertTrue(t.result()["passed"])

    def test_recovery_examples(self):
        rows = verify(load())
        luna = rows["gpt-6-luna", "tool", 13]
        self.assertEqual([s["proposal"] for s in luna["trace"]], ["S"] * 6)
        qwen = rows["Qwen3-1.7B-4bit", "schema", 13]
        self.assertEqual((qwen["initial"], qwen["final"]), (72, 504))
        self.assertEqual(
            sum(
                r["duplicate"]
                for (m, k, _), r in rows.items()
                if m == qwen["model"] and k == "schema"
            ),
            28,
        )
        self.assertTrue(rows["glm-5.3-flash", "tool", 16]["passed"])
        self.assertFalse(rows["glm-5.3-flash", "letter", 16]["passed"])

    def test_panel(self):
        rows = load()
        data = verify(rows)
        self.assertEqual(len(data), 1410)
        for m in MODELS:
            base = [data[m, "letter", i] for i in range(30)]
            for k in modes(m):
                group = [data[m, k, i] for i in range(30)]
                s = summary(group, base)
                self.assertEqual(
                    s["passed"] - sum(t["passed"] for t in base),
                    s["gained"] - s["lost"],
                )
        self.assertEqual(set(data), set(KEYS))
        with self.assertRaises(ValueError):
            verify(rows[:-1] + rows[:1])
        rows[0]["final"] += 1
        with self.assertRaises(ValueError):
            verify(rows)
