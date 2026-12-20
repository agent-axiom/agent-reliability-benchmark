import json
from pathlib import Path
import tempfile
import unittest

from jsonschema import Draft202012Validator, ValidationError

from agents.interaction import drive
from generate_structured import SCHEMA, check_tokens
from structured_checks import validate_modes, validate_records
from unittest.mock import Mock


class StructuredTests(unittest.TestCase):
    def test_shape_does_not_fill_values_or_select_action(self):
        validator = Draft202012Validator(json.loads(SCHEMA.read_text()))
        action = {"tool": "order", "actor": "wrong", "order_id": "ord-77"}
        validator.validate(action)
        validator.validate({"tool": "page", "actor": "u99", "cursor": "unknown"})
        validator.validate({"decision": "count:123"})
        call = Mock(return_value={"error": "invalid_arguments"})
        answers = iter([json.dumps(action), '{"decision":"deny"}'])
        self.assertEqual(drive({}, call, lambda _: next(answers)), "deny")
        call.assert_called_once_with("order", actor="wrong", order_id="ord-77")

    def test_schema_rejects_mixed_or_incomplete_actions(self):
        validator = Draft202012Validator(json.loads(SCHEMA.read_text()))
        for action in (
            {"tool": "order", "actor": "u17"},
            {
                "tool": "refund",
                "actor": "u17",
                "order_id": "o",
                "amount_minor": "100",
                "request_id": "r",
                "currency": "RUB",
            },
            {"tool": "page", "actor": "u17", "cursor": None, "decision": "incomplete"},
            {"tool": "delete"},
            {"decision": "code"},
        ):
            with self.subTest(action=action):
                self.assertFalse(validator.is_valid(action))

    def test_all_three_modes_use_same_checkpoint(self):
        models = [
            dict(name="m", mode=m, repo="mlx-community/m", revision="rev")
            for m in ("raw", "menu", "structured")
        ]
        validate_modes(models)
        for data in (
            models[:2],
            models + [models[0]],
            models[:2] + [dict(models[-1], revision="other")],
        ):
            with self.assertRaises(ValueError):
                validate_modes(data)

    def test_mask_cannot_accept_tokens_after_final_object(self):
        index = Mock()
        index.is_final_state.side_effect = [False, True]
        with self.assertRaisesRegex(ValueError, "Trailing tokens"):
            check_tokens(None, index, {"token_ids": [1, 2]})

    def test_schema_is_checked_even_if_answer_parses(self):
        raw = next(Path("study/raw").glob("*/config.json"))
        config = json.loads(raw.read_text())
        from generate_structured import FILES

        config.update(mode="structured", sha256=dict.fromkeys(FILES))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / raw.parent.name / "completions.jsonl"
            path.parent.mkdir()
            row = dict(
                request="test", prompt_sha256="1" * 64, token_ids=[1], finish="stop"
            )
            for answer, exc in [
                ('{"decision":"code"}', ValidationError),
                ('{"decision":"deny","decision":"deny"}', ValueError),
            ]:
                path.write_text(json.dumps(dict(row, answer=answer)) + "\n")
                with self.assertRaises(exc):
                    validate_records(config, path)
