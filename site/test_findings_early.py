"""Offline tests for the replayed 001–010 experiment summaries."""

import csv
import re
import tempfile
import unittest
from pathlib import Path

from findings_early import ARMS, finding
from translate_ru import validate


LAB = Path(__file__).resolve().parents[1] / "docs/lab"
FOLDERS = {
    "001": LAB,
    "002": LAB / "recovery",
    "003": LAB / "interface",
    "004": LAB / "releases",
    "005": LAB / "real-bugs",
    "006": LAB / "missing-test",
    "007": LAB / "repair",
    "008": LAB / "transfer",
    "009": LAB / "memory",
    "010": LAB / "memory-check",
}


class EarlyFindings(unittest.TestCase):
    def test_current_tables_return_matched_bilingual_measurements(self):
        self.assertEqual(FOLDERS.keys(), ARMS.keys())
        for number, folder in FOLDERS.items():
            with self.subTest(number=number):
                en, ru = finding(number, folder)
                validate([en], [ru])
                self.assertGreaterEqual(len(re.findall(r"\d+", en)), 3)
                self.assertIn(".", en)
                self.assertIn(".", ru)

    def test_paired_recovery_can_change_direction(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = FOLDERS["002"] / "summary.csv"
            with source.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            for winner in ("base", "hybrid"):
                for row in rows:
                    pairs = 15 if row["arm"] == winner else 0
                    row.update(pairs=pairs, passed=2 * pairs, before=pairs, after=pairs)
                with (folder / "summary.csv").open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(reversed(rows))
                en, ru = finding("002", folder)
                validate([en], [ru])
                expected = ["150", "0", "0"] if winner == "base" else ["0", "0", "150"]
                self.assertEqual(re.findall(r"(\d+)/150", en), expected)

    def test_only_replayed_model_cells_count_toward_release_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            names = ["Rule policy", "Always retry", "Always review"]
            rows = [f"model{i},4,6,2" for i in range(10)]
            rows.extend(f"{name},9,1,5" for name in names)
            (folder / "summary.csv").write_text(
                "model,caught,missed,default\n" + "\n".join(rows) + "\n"
            )
            en, ru = finding("004", folder)
            validate([en], [ru])
            self.assertEqual(re.findall(r"\d+", en), ["100", "20", "40", "9", "10"])

    def test_missing_ambiguous_and_invalid_cells_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            filename = "experiment008-scores.csv"
            header, *rows = (FOLDERS["008"] / filename).read_text().splitlines()
            first = rows[0].split(",")
            for invalid in (
                [header, *rows[1:]],
                [header, *rows, rows[0]],
                [header + ",robust", *rows],
                *(
                    [header, ",".join(first[:2] + [bad] + first[3:]), *rows[1:]]
                    for bad in ("nan", "inf", "", "1.2", "-1", "17")
                ),
            ):
                (folder / filename).write_text("\n".join(invalid))
                with self.assertRaises(ValueError):
                    finding("008", folder)


if __name__ == "__main__":
    unittest.main()
