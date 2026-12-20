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
