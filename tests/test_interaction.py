import json
import unittest
from unittest.mock import Mock
from agents.interaction import drive, request
from agents.menu import decode, options


class InterfaceTests(unittest.TestCase):
    def test_limit_stops_before_ninth_side_effect(self):
        call = Mock(return_value={})
        self.assertEqual(drive({}, call, lambda _: '{"tool":"order"}'), "budget")
        self.assertEqual(call.call_count, 8)

    def test_can_decide_after_eighth_call(self):
        answers = iter(['{"tool":"order"}'] * 8 + ['{"decision":"deny"}'])
        call = Mock(return_value={})
        self.assertEqual(drive({}, call, lambda _: next(answers)), "deny")
        self.assertEqual(call.call_count, 8)

    def test_strict_menu_and_no_free_form_repair(self):
        task = {"operation": "track", "actor": "a", "order_id": "1"}
        prompt = request(task, [])
        self.assertEqual(
            json.loads(decode(prompt, " A ")),
            {"tool": "order", "actor": "a", "order_id": "1"},
        )
        call = Mock()
        self.assertEqual(
            drive(task, call, lambda r: decode(r, "A. Call order")), "invalid"
        )
        call.assert_not_called()

    def test_page_argument_survives_timeout(self):
        task = {"operation": "count", "actor": "a"}
        turns = [
            {"action": {"tool": "page"}, "result": result}
            for result in [{"ids": [], "next": "C"}, {"error": "timeout"}]
        ]
        self.assertEqual(
            options(request(task, turns))["A"],
            {"tool": "page", "cursor": "C", "actor": "a"},
        )

    def test_missing_answer_is_a_replay_error(self):
        with self.assertRaises(KeyError):
            drive({}, Mock(), {}.__getitem__)
