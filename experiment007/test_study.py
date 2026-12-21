import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from study import diagnostic, BASE
from paired_report import paired


class Tests(unittest.TestCase):
    def test_blind(self):
        with TemporaryDirectory() as root:
            d = Path(root) / "checks" / "m"
            d.mkdir(parents=True)
            (d / "B01-parent-0.log").write_text("E old exception")
            (d / "B01-fix-0.log").write_text("E secret")
            row = dict(screen="ready", id="B01", pairs=[["pass", "fail"]])
            msg = diagnostic(Path(root), "m", row)
            row["pairs"][0][0] = "fail"
            self.assertEqual(msg, diagnostic(Path(root), "m", row))
            self.assertIn("old exception", msg)
            self.assertNotIn("secret", msg)

    def test_equal_totals(self):
        group = [
            dict(next(r for r in BASE.values() if r["accepted"] == v), accepted=not v)
            for v in [True, False]
        ]
        result = paired(group)
        self.assertEqual((result["hits"], result["gains"], result["losses"]), (1, 1, 1))
