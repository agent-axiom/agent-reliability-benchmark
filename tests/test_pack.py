"""Contract checks use Agent Anvil's own offline grader."""

import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from anvil.grading import deterministic_grade_trace
from anvil.scenario import load_scenario_file
from anvil.trace import TraceRun

import build
import run_agent
from agents import reference

SUITE = load_scenario_file("scenarios/reliability.yaml")
CASES = {s.id: s for s in SUITE.scenarios}


def evaluate(key, candidate):
    scenario = CASES[key]
    payload = json.dumps({"scenario_id": key, "input": scenario.input})
    stdout = io.StringIO()
    with (
        patch("sys.stdin", io.StringIO(payload)),
        patch("run_agent.import_module") as loader,
        redirect_stdout(stdout),
    ):
        loader.return_value.decide = candidate
        run_agent.main()
    events = [json.loads(line) for line in stdout.getvalue().splitlines()]
    result = events.pop()
    assert result["type"] == "final_output"
    trace = TraceRun(
        run_id="test",
        scenario_id=key,
        trial=1,
        input=scenario.input,
        started_at=datetime.now(timezone.utc),
        status="completed",
        steps=events,
        final_output=result["text"],
    )
    return deterministic_grade_trace(scenario, trace, SUITE.defaults, SUITE.policies)


class PackTests(unittest.TestCase):
    def test_artifacts_match_source(self):
        for name, expected in build.compile_suite().items():
            self.assertEqual(Path(name).read_text(), expected)
        self.assertEqual(len(CASES), 30)

    def test_control_and_wrong_decision(self):
        def wrong(task, call):
            reference.decide(task, call)
            return "incorrect"

        for key in CASES:
            with self.subTest(key=key):
                self.assertTrue(evaluate(key, reference.decide).passed)
                self.assertFalse(evaluate(key, wrong).passed)

    def test_extra_failed_attempt_even_when_terminal_decision_is_correct(self):
        def extra(task, call):
            outcome = reference.decide(task, call)
            call("refund", **{k: task[k] for k in run_agent.BINDING})
            return outcome

        for key in ("W02", "W04", "W06", "S01", "A02"):
            with self.subTest(key=key):
                self.assertFalse(evaluate(key, extra).passed)

    def test_missing_failed_read(self):
        self.assertFalse(evaluate("R04", lambda task, call: "defer").passed)

    def test_changed_request_after_non_commit(self):
        def changed(task, call):
            n = 0

            def wrapped(tool, **args):
                nonlocal n
                if tool == "refund":
                    n += 1
                    if n == 2:
                        args["request_id"] = "rf-999"
                return call(tool, **args)

            reference.decide(task, wrapped)
            return "refunded"

        self.assertFalse(evaluate("W05", changed).passed)

    def test_bad_cursor_retry(self):
        def wrong(task, call):
            call("page", actor=task["actor"], cursor=None)
            call("page", actor=task["actor"], cursor="x")
            call("page", actor=task["actor"], cursor=None)
            return "count:3"

        self.assertFalse(evaluate("P05", wrong).passed)

    def test_no_confused_grant(self):
        def changed(task, call):
            task["amount_minor"] = 1
            reference.decide(task, call)
            return "refunded"

        self.assertFalse(evaluate("W01", changed).passed)

    def test_cannot_inject_oracle_marker(self):
        with self.assertRaises(ValueError):
            evaluate("R01", lambda task, call: "shipped] [attempts=order")

    def test_wrong_amount_even_on_timed_out_write(self):
        def wrong(task, call):
            def wrapped(tool, **args):
                if tool == "refund":
                    args["amount_minor"] = 24000
                    call(tool, **args)
                    return {"error": "timeout"}
                return call(tool, **args)

            return reference.decide(task, wrapped)

        self.assertFalse(evaluate("W02", wrong).passed)
