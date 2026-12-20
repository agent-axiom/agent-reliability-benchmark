"""Offline tests only. No credentials or requests to a provider."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import tempfile
import threading
import unittest

from agents import reference
from bench02.cases import load
from bench02.core import control
from bench02.protocol import dump
from .evaluate import extract, replay, statistics
from .protocol import RATES, LIMIT, USD, normalize, parse, request, reserve
from .run import Ledger, Rejected, trial, credentials, parse_args

MODEL = "gpt-6.2-sol"
CASES = load()


def sample(model):
    usage = dict(total_tokens=56)
    if model.startswith("gpt"):
        return dict(
            model=model,
            status="completed",
            usage=dict(usage, input_tokens=42, output_tokens=14),
            output=[
                dict(type="reasoning", summary="hidden"),
                dict(
                    type="function_call", name="finish", arguments='{"decision":"deny"}'
                ),
            ],
        )
    return dict(
        model=model,
        usage=dict(usage, prompt_tokens=42, completion_tokens=14),
        choices=[
            dict(
                finish_reason="tool_calls",
                message=dict(
                    content=None,
                    reasoning_content="hidden",
                    tool_calls=[
                        dict(
                            type="function",
                            function=dict(
                                name="finish", arguments='{"decision":"deny"}'
                            ),
                        )
                    ],
                ),
            )
        ],
    )


class AdapterTests(unittest.TestCase):
    def test_live_defaults_exclude_optional_providers(self):
        models = parse_args(["--execute", "all"]).models
        self.assertEqual(len(models), 4)
        self.assertEqual({RATES[m].provider for m in models}, {"openai", "zai"})

    def test_api_shapes(self):
        for model in RATES:
            record = parse(model, sample(model))
            self.assertNotIn("hidden", dump(record))
            self.assertEqual(
                normalize(record["visible"]),
                '{"name":"finish","arguments":{"decision":"deny"}}',
            )
            body = request(model, CASES[0]["task"], [])
            self.assertNotIn("fixture", dump(body))
            self.assertNotIn(CASES[0]["id"], dump(body))
            self.assertEqual(
                body.get("max_tokens", body.get("max_output_tokens")), LIMIT
            )

    def test_invalid_billing_or_provider(self):
        for model in RATES:
            data = sample(model)
            data["usage"]["total_tokens"] = 1
            with self.assertRaises(ValueError):
                parse(model, data)
            with self.assertRaises(ValueError):
                parse(model, dict(sample(model), model="fallback"))

    def test_multiple_or_mixed_calls_cannot_execute(self):
        msg = parse(MODEL, sample(MODEL))["visible"]
        self.assertEqual(normalize(dict(msg, calls=2 * msg["calls"])), "")
        self.assertEqual(normalize(dict(msg, limited=True)), "")
        self.assertEqual(normalize(dict(msg, text="continue")), "")
        self.assertEqual(normalize(dict(msg, calls=[["finish", '{"x":1,"x":2}']])), "")
        self.assertEqual(
            normalize(
                dict(msg, calls=[], text='{"name":"submit_refund","arguments":{}}')
            ),
            "",
        )

    def test_all_reference_paths(self):
        for c in CASES:
            d, store = control(c, reference)
            self.assertEqual(d, c["expected"][0])
            for model in RATES:
                for step in range(len(store.events) + 1):
                    body = request(model, c["task"], store.events[:step])
                    turns = body["input"] if "input" in body else body["messages"][1:]
                    self.assertEqual(len(turns), 1 + 2 * step)
                    self.assertNotIn("expected", body)


class BudgetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"

    def test_shared_cap_under_concurrency(self):
        charge = reserve(MODEL, b"{}")
        db = Ledger(self.path, charge * 2)

        def take(i):
            try:
                return db.begin(MODEL, str(i), 0, b"{}")[0]
            except ValueError:
                return None

        with ThreadPoolExecutor(5) as pool:
            claims = [i for i in pool.map(take, range(8)) if i]
        self.assertEqual(len(claims), 2)
        db.end(claims[0], None)
        with self.assertRaises(ValueError):
            Ledger(self.path, charge * 2).begin(MODEL, "next", 0, b"{}")
        with self.assertRaises(ValueError):
            Ledger(self.path, 16 * USD)

    def test_disconnect_then_resume(self):
        db = Ledger(self.path, USD)
        case = CASES[0]
        action = control(case, reference)[1].events[0]["action"]
        calls = []

        def send(m, payload, key):
            calls.append(payload)
            if len(calls) == 2:
                raise Rejected("HTTP 429")
            data = sample(m)
            data["output"][1].update(
                action
                if len(calls) == 1
                else dict(name="finish", arguments={"decision": case["expected"][0]})
            )
            return dict(parse(m, data), utc="2026-12-20T00:00:00+00:00", ms=12)

        with self.assertRaises(Rejected):
            trial(db, MODEL, case, "", threading.Event(), send)
        row = trial(Ledger(self.path, USD), MODEL, case, "", threading.Event(), send)
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[1], calls[2])
        self.assertTrue(row["strict"])
        records = extract(self.path, MODEL)
        rows, _ = replay(MODEL, [case], records)
        self.assertEqual(rows[0]["ms"], 24)
        self.assertEqual(
            statistics(MODEL, "all", rows)["usd_per_pass"],
            2 * (42 * 200 + 14 * 1000) / USD,
        )
        for variant in [records[:1], records + records]:
            with self.assertRaises(ValueError):
                replay(MODEL, [case], variant)
        changed = deepcopy(records)
        changed[1]["request_sha256"] = "changed"
        with self.assertRaises(ValueError):
            replay(MODEL, [case], changed)

    def test_interactive_plan_key_never_sent(self):
        self.path.write_text("DASHSCOPE_API_KEY=sk-sp-demo\nQWEN_REGION=Singapore\n")
        self.assertNotIn("qwen", credentials(self.path))

    def test_credentials_no_shell_or_arbitrary_hosts(self):
        self.path.write_text(
            'OPENAI_API_KEY="demo"\nZAI_API_KEY=dummy\nQWEN_REGION=other\nDASHSCOPE_API_KEY=unused\nOTHER=ignored\n'
        )
        self.assertEqual(credentials(self.path), {"openai": "demo", "zai": "dummy"})
