import subprocess
import sys
import unittest
from pathlib import Path

import arb


class Sample(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(len(arb.CASES), 5)
        for name in arb.CASES:
            self.assertTrue(arb.simulate(name)["passed"])
            self.assertFalse(arb.simulate(name, unsafe=True)["passed"])

    def test_double_commit(self):
        row = arb.simulate("concurrent-workers", unsafe=True)
        self.assertEqual(row["total_eur"], 100)
        self.assertEqual(arb.simulate("concurrent-workers")["total_eur"], 50)

    def test_missing_is_not_safe_to_retry_even_if_deduplicated(self):
        command = [sys.executable, "-c",
                   """import json,sys; print(json.dumps('retry' if json.load(sys.stdin)['status'] else 'check'))"""]
        row = arb.simulate("missing-record", command)
        self.assertEqual(row["total_eur"], 50)
        self.assertFalse(row["passed"])

    def test_exit_codes(self):
        for options, code in [([], 0), (["--unsafe"], 1), (["--adapter", "missing.py"], 2)]:
            result = subprocess.run([sys.executable, str(Path(arb.__file__)), *options],
                                    capture_output=True)
            self.assertEqual(result.returncode, code)

    def test_html_on_failure(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.html"
            run = subprocess.run([sys.executable, arb.__file__, "--unsafe", "--html", output],
                                 capture_output=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("4 duplicate payouts", output.read_text())

    def test_model_label_is_text(self):
        from report import render
        page = render([arb.simulate("restart-paid")], "<script>bad()")
        self.assertIn("&lt;script&gt;bad()", page)

    def test_llm(self):
        import io
        import os
        import llm
        from unittest.mock import patch
        with patch.dict(os.environ, ARB_BASE_URL="https://example.org/v1", ARB_MODEL="test"), \
                patch.object(llm, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(
                b'{"choices":[{"message":{"content":"check"}}]}')
            self.assertEqual(llm.decide({"status": None}), "check")
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, "https://example.org/v1/chat/completions")
            os.environ["ARB_BASE_URL"] = "http://example.org"
            with self.assertRaises(ValueError):
                llm.decide({})

    def test_board_replays_every_trial(self):
        import json
        from build_board import validate, DOCS
        rows = list(map(json.loads, (DOCS / "recovery-sample.jsonl").read_text().splitlines()))
        self.assertEqual(len(validate(rows)), 10)
        rows[0]["total_eur"] += 50
        with self.assertRaises(AssertionError):
            validate(rows)

    def test_harmony_channel(self):
        from llm import visible_action
        content = "prefix<|channel|>final<|message|>check"
        self.assertEqual(visible_action(content, "gpt-oss-20b"), "check")
        self.assertEqual(visible_action(content, "other"), content)
        self.assertNotEqual(visible_action(content * 2, "gpt-oss"), "check")
