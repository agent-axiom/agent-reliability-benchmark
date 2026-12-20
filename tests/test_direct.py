import unittest
from unittest.mock import Mock

from generate_direct import DATE, PINS, render


class DirectTests(unittest.TestCase):
    def test_prompt_has_only_an_empty_thinking_block_after_the_task(self):
        tok = Mock()
        name = next(name for name in PINS if name.startswith("DeepSeek-"))
        tok.apply_chat_template.return_value = "task<｜Assistant｜><think>\n"
        self.assertEqual(
            render(tok, name, []), "task<｜Assistant｜><think>\n\n</think>\n\n"
        )

    def test_system_date_is_frozen_and_task_text_is_untouched(self):
        tok = Mock()
        name = next(name for name in PINS if name.startswith("gpt-oss-"))
        tok.apply_chat_template.return_value = "Current date: 2025-01-01\nUser\nCurrent date: 2025-02-01\n<|start|>assistant"
        self.assertEqual(
            render(tok, name, []),
            f"Current date: {DATE}\nUser\nCurrent date: 2025-02-01\n"
            "<|start|>assistant<|channel|>final<|message|>",
        )

    def test_changed_template_requires_review(self):
        tok = Mock()
        tok.apply_chat_template.return_value = "task"
        for name in PINS:
            with self.assertRaises(ValueError):
                render(tok, name, [])
