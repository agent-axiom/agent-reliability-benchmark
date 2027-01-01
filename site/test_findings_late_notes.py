"""Regression checks for the secondary results in labs 020–028."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from findings_late_notes import notes

LAB = Path(__file__).resolve().parents[1] / "docs/lab"


class SupportingNotes(unittest.TestCase):
    def test_preserve_finding_and_editorial_changes(self):
        for i in range(20, 29):
            n = f"{i:03}"
            folder = next(LAB.glob(f"*/experiment{n}.jsonl")).parent
            source = (folder / "index.html").read_text(encoding="utf-8")
            headline = re.findall(r'<p\b[^>]*\bid="finding"[^>]*>.*?</p>', source, re.S)
            with self.subTest(n=n):
                html = notes(n, folder, source)
                for text in headline:
                    self.assertIn(text, html)
                self.assertEqual(notes(n, folder, html), html)
                self.assertNotIn("seed 0 produces a wrong pick", html)
                self.assertNotIn("Flash won 2,910", html)
                self.assertNotIn("Sol gave 98.12% on the same holdouts", html)
                self.assertNotIn("32 failures hidden by one number", html)
                self.assertNotIn("missed the best held-out score in all", html)
                if n == "028":
                    self.assertEqual(html, source)

    def test_subsequent_data_changes_and_manual_edits(self):
        source = """<p>
          GPT-6.2 Sol led this field with 498 correct answers out of 512. Always
          picking Sol was within four hits of the best on every split. In a
          follow-up check without Sol, the advantage of hard tests fell from
          23.36 to 1.78 percentage points (83.66% versus 81.89%).
        </p>"""
        temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        scores = temp / "experiment024-scores.jsonl"

        def render(html, hits):
            row = dict(role="candidate", model="gpt-6.2-sol", calls=512, hits=hits)
            scores.write_text(json.dumps(row), encoding="utf-8")
            return notes("024", temp, html)

        first = render(source, 104)
        self.assertIn("104/512", first)
        second = render(first, 237)
        self.assertIn("237/512", second)
        self.assertNotIn("104/512", second)
        manual = second.replace("237/512", "a different result")
        self.assertEqual(render(manual, 238), manual)
        self.assertEqual(
            render("<p>Unrelated note.</p>", 201), "<p>Unrelated note.</p>"
        )
        with self.assertRaises(ValueError):
            render(second, 513)


if __name__ == "__main__":
    unittest.main()
