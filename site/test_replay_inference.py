"""Exercise local inference and frozen plans without downloading model weights."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from replay_description import inferred_metrics
from replay_inference import local_proposal
from replay_template import read_plan


class Inference(unittest.TestCase):
    def setUp(self):
        self.passages = [
            ("index.html", "Study throughput."),
            ("PROTOCOL.md", "For each model, divide total tokens by total seconds."),
        ]
        self.rows = [
            {"tokens": 20, "seconds": 3, "model": "private-A", "response": "RAW TEXT"},
            {"tokens": 40, "seconds": 7, "model": "private-B", "response": "other"},
        ]
        self.answer = {
            "source": 2,
            "expression": "sum(tokens)/sum(seconds)",
            "where": "",
            "group_by": ["model"],
        }

    def test_rederive_from_citation_without_seeing_answer_or_row_values(self):
        with patch(
            "replay_inference.complete_json",
            side_effect=[
                self.answer,
                dict(self.answer, source=1, expression="sum(tokens) / sum(seconds)"),
            ],
        ) as model:
            frozen = local_proposal(Path("/local"), self.passages, self.rows)
        self.assertEqual(frozen["expression"], "sum(tokens) / sum(seconds)")
        self.assertEqual(
            inferred_metrics(self.rows, self.passages, frozen)["total"]["value"], 6
        )
        first, second = (call.args[1] for call in model.call_args_list)
        self.assertNotIn("RAW TEXT", json.dumps(first))
        self.assertNotIn("private-A", json.dumps(second))
        self.assertEqual(first["columns"]["seconds"], ["number"])
        self.assertEqual(
            second, {"columns": first["columns"], "passage": self.passages[1][1]}
        )

    def test_abstain_or_reject_disagreement_even_on_equal_totals(self):
        null = {"source": 0, "expression": "", "where": "", "group_by": []}
        with patch("replay_inference.complete_json", return_value=null) as model:
            self.assertIsNone(local_proposal(None, self.passages, self.rows))
            model.assert_called_once()
        for wrong in (
            null,
            dict(self.answer, source=1, group_by=[]),
            dict(self.answer, source=1, expression="mean(tokens) / mean(seconds)"),
            dict(self.answer, source=1, expression="sum(seconds) / sum(tokens)"),
        ):
            with (
                self.subTest(wrong=wrong),
                patch(
                    "replay_inference.complete_json", side_effect=[self.answer, wrong]
                ),
            ):
                with self.assertRaisesRegex(ValueError, "disagreed"):
                    local_proposal(None, self.passages, self.rows)

    def test_unsafe_or_unsubstantiated_outputs_fail_before_review(self):
        for update in (
            {"source": False},
            {"source": 3},
            {"source": 1},
            {"group_by": "model"},
            {"group_by": ["response"]},
            {"expression": "sum(tokens) + 47"},
            {"expression": "sum(tokens) + 2"},
            {"where": "seconds > 0"},
            {"expression": "sum(missing)"},
            {"expression": "42"},
            {"expression": "mean(__import__('os').getpid())"},
            {"where": "model == 'hacked'"},
            {"where": "seconds < 500"},
            {"expression": "sum(tokens) / 0"},
            {"script": "print(1)"},
            {"value": 6},
        ):
            with (
                self.subTest(update=update),
                patch(
                    "replay_inference.complete_json", return_value=self.answer | update
                ) as model,
            ):
                with self.assertRaises(ValueError):
                    local_proposal(None, self.passages, self.rows)
                model.assert_called_once()

    def test_bound_to_one_experiment_and_schema(self):
        base = {
            "experiment": "experiment101",
            "model": "Qwen3.5-4B-Q4_K_M",
            "version": 1,
            "context_sha256": "a" * 64,
            "proposal": self.answer,
        }
        experiment = Path("experiment101")
        self.assertEqual(read_plan(json.dumps(base), experiment), base)
        for change in (
            {"experiment": "experiment102"},
            {"version": True},
            {"model": "other"},
            {"extra": "file"},
            {"context_sha256": "bad"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                read_plan(json.dumps(base | change), experiment)


if __name__ == "__main__":
    unittest.main()
