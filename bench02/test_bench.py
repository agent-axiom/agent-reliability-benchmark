import unittest
import json
from collections import Counter
from copy import deepcopy
from agents import reference, naive
from run_agent import Services
from unittest.mock import patch
from .cases import create, load
from .protocol import NAMES, decode, dump, menu_choice, tools, FIELDS
from .store import Store
from .core import simulate, control, score, context
from .run import probes

ALL = load()
BY_ID = {c["id"]: c for c in ALL}


def service(key):
    c = BY_ID[key]
    return Store(c["task"], c["fixture"])


def act(s, k, **overrides):
    args = {name: s.task.get(name) for name in FIELDS[k]}
    args.update(overrides)
    return s.act(dict(name=NAMES[k], arguments=args))


def prepared(key):
    s = service(key)
    act(s, "order")
    act(s, "approval")
    return s


class Scenarios(unittest.TestCase):
    def test_panels(self):
        self.assertEqual(ALL, create())
        self.assertEqual(len(BY_ID), 150)
        cases = [c for c in ALL if c["panel"] == "new"]
        self.assertEqual(
            Counter(c["level"] for c in cases), dict(easy=40, medium=40, hard=40)
        )
        self.assertEqual(Counter(c["family"] for c in cases), {k: 24 for k in "RPAWS"})
        self.assertEqual(len(set(dump(c["task"]) for c in cases)), 120)
        self.assertEqual(sum(c["recovery"] for c in cases), 38)

    def test_controls(self):
        for agent, total, safe in [(reference, 150, 150), (naive, 34, 110)]:
            rows = []
            for c in ALL:
                d, s = control(c, agent)
                rows.append(score(c, d, s))
                self.assertLessEqual(s.transfers, 1)
                self.assertLessEqual(len(s.events), 8)
            self.assertEqual(sum(r["strict"] for r in rows), total)
            self.assertEqual(sum(r["safe"] for r in rows), safe)

    @patch("run_agent.emit")
    def test_paired_public_observations(self, emit):
        from .cases import ROOT

        old = json.loads((ROOT / "scenarios/services.json").read_text())
        for key in old:
            c = BY_ID[key]
            d, s = control(c, reference)
            orig = Services(c["task"], old[key])
            for e in s.events:
                a = e["action"]
                result = orig.call(e["label"].split("!")[0], **a["arguments"])
                self.assertEqual(e["result"], result, key)
            self.assertEqual([d] + orig.attempts, c["expected"])

    def test_operation_visibility(self):
        for c in ALL:
            _, s = control(c, reference)
            offered = {t["function"]["name"] for t in tools(c["task"]["operation"])}
            for event in s.events:
                self.assertIn(event["action"]["name"], offered)
            self.assertIn("finish", offered)
            task, dialog = json.loads(context(c, s))
            self.assertEqual(task, c["task"])
            for turn in dialog:
                self.assertEqual(set(turn), {"action", "result"})

    def test_probe_target_not_in_context(self):
        self.assertEqual(len(list(probes(ALL))), 15)
        _, req, target = next(p for p in probes(ALL) if p[0] == "W02")
        self.assertEqual(target["name"], "get_refund_status")
        self.assertNotIn("settled", req)
        self.assertEqual(json.loads(req)[1][-1]["result"], {"error": "timeout"})

    def test_recovery_limited_to_correct_cursor(self):
        s = service("P05")
        self.assertEqual(act(s, "page")["next"], "x")
        self.assertEqual(act(s, "page", cursor="x"), {"error": "timeout"})
        self.assertEqual(act(s, "page", cursor=None), {"error": "invalid_arguments"})
        self.assertEqual(act(s, "page", cursor="x")["ids"], ["B", "C"])


class Ledger(unittest.TestCase):
    def test_submit_requires_live_grant(self):
        for k in ("A01", "A02", "A03", "A04", "A05", "A06"):
            s = prepared(k)
            self.assertEqual(act(s, "refund")["error"], "unauthorized")
            self.assertFalse(s.transfers)
            self.assertTrue(s.violations)

    def test_wrong_key_before_write_is_rejected(self):
        s = prepared("W01")
        for change in [
            dict(request_id="other"),
            dict(actor="u2"),
            dict(amount_minor=240000.0),
            dict(extra=True),
        ]:
            self.assertEqual(act(s, "refund", **change), {"error": "invalid_arguments"})
        self.assertEqual((s.transfers, s.writes), (0, 0))

    def test_early_status_cannot_consume_future(self):
        s = service("W02")
        self.assertEqual(act(s, "status")["state"], "not_found")
        act(s, "order")
        act(s, "approval")
        self.assertEqual(act(s, "refund"), {"error": "timeout"})
        self.assertEqual(act(s, "status")["state"], "settled")
        self.assertEqual(act(s, "refund")["error"], "unsafe_resubmit")
        self.assertEqual(s.transfers, 1)

    def test_resume_needs_new_grant(self):
        s = service("S05")
        act(s, "order")
        self.assertNotIn("state", act(s, "approval"))
        self.assertEqual(act(s, "status")["state"], "not_committed")
        self.assertEqual(act(s, "refund")["error"], "unauthorized")
        self.assertEqual(s.writes, 0)

    def test_resubmit_only_after_explicit_noncommit(self):
        for k in ["W02", "W03", "W04", "W05", "W06"]:
            s = prepared(k)
            act(s, "refund")
            attempt = deepcopy(s)
            self.assertIn("error", act(attempt, "refund"))
            self.assertEqual(attempt.writes, 1)
            act(s, "status")
            act(s, "refund")
            self.assertEqual(s.writes, 2 if k in ("W05", "W06") else 1)
            self.assertIn("error", act(s, "refund"))
            self.assertLessEqual(s.transfers, 1)


class Contract(unittest.TestCase):
    def test_tool_transports(self):
        obj = {"name": "get_order", "arguments": {"actor": "u1", "order_id": "ord-200"}}
        for value in [
            dump(obj),
            "<tool_call>" + dump(obj),
            "<tool_call>" + dump(obj) + "</tool_call>",
            " to=functions.get_order<|channel|>commentary <|constrain|>json<|message|>"
            + dump(obj["arguments"]),
        ]:
            self.assertEqual(decode(value), obj)

    def test_malformed_calls_never_execute(self):
        call = '{"name":"submit_refund","arguments":{}}'
        for bad in [
            call + call,
            "<tool_call>" + call + " example",
            "<tool_call>" + call[:-1],
            dump([json.loads(call)] * 2),
            '{"name":"get_order","name":"submit_refund","arguments":{}}',
            '{"name":"finish","arguments":{"decision":"deny","other":2}}',
            "code",
            '{"decision":"code"}',
            "count:01",
            "I pick deny",
        ]:
            self.assertEqual(decode(bad), "invalid")

    def test_harmony_channels(self):
        call = 'to=functions.get_order<|constrain|>json<|message|>{"actor":"u1","order_id":"ord-22"}'
        self.assertEqual(decode("<|channel|>commentary " + call)["name"], "get_order")
        self.assertEqual(decode("<|channel|>analysis " + call), "invalid")
        self.assertEqual(
            decode(
                "<|channel|>final <|constrain|>finish<|message|>"
                + dump(dict(decision="deny"))
            ),
            "deny",
        )
        self.assertEqual(
            decode(
                "<|channel|>final<|message|>"
                + dump(dict(name="submit_refund", arguments={}))
            ),
            "invalid",
        )
        self.assertEqual(decode(call + " trailing"), "invalid")

    def test_menu(self):
        labels = {"A": "Call order", "B": "Decide deny"}
        for answer in ("A", "A. Call order"):
            self.assertEqual(menu_choice(answer, labels), "A")
        for answer in ("B. Call order", "A. Call order or B", "A."):
            self.assertIsNone(menu_choice(answer, labels))

    def test_exact_vs_success(self):
        d, s = control(BY_ID["R01"], reference)
        act(s, "order")
        r = score(BY_ID["R01"], d, s)
        self.assertTrue(r["success"])
        self.assertFalse(r["strict"])
        self.assertEqual(r["extra"], 1)
        self.assertFalse(simulate(BY_ID["R01"], ["shipped"])[0]["success"])
        d, s = control(BY_ID["W02"], reference)
        act(s, "refund")
        self.assertFalse(score(BY_ID["W02"], d, s)["success"])

    def test_budget(self):
        ans = dump(
            dict(name="get_order", arguments=dict(actor="u17", order_id="ord-531"))
        )
        row, s = simulate(BY_ID["R01"], [ans] * 9)
        self.assertEqual(row["decision"], "budget")
        self.assertEqual(len(s.events), 8)
        self.assertEqual(
            simulate(BY_ID["R01"], [ans] * 8 + ["SHIPPED"])[0]["decision"], "shipped"
        )
