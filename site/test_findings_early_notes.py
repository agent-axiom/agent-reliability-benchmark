"""Check updates to secondary results without editing real experiments."""

import csv
import tempfile
import unittest
from pathlib import Path

from findings_early_notes import notes
from test_findings_early import FOLDERS


class EarlyNotes(unittest.TestCase):
    def test_published_pages_are_stable_after_one_pass(self):
        for number, folder in FOLDERS.items():
            with self.subTest(number=number):
                source = (folder / "index.html").read_text(encoding="utf-8")
                result = notes(number, folder, source)
                self.assertEqual(notes(number, folder, result), result)
                self.assertEqual(result.count("<h1"), source.count("<h1"))
                self.assertEqual(result.count("<script"), source.count("<script"))
                for old in (
                    "Only 44 correct proposals.",
                    "136 fewer format failures.",
                    "Same score, different bugs",
                    "Different directions by group",
                    "Neither surpassed no memory.",
                    "All 193 selections",
                ):
                    self.assertNotIn(old, result)

    def test_replaying_twice_updates_numbers_and_keeps_editorial_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            filename = "experiment008-scores.csv"
            with (FOLDERS["008"] / filename).open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            original = "Across the four hosted models, robust hits rose from 53 to 56 out of 64 with retrieval. The shuffled control scored 53. Across six local models, hits fell from 21 to 9 out of 96. Shuffling scored 11."
            manual = "<p>Our revision. 53/64</p>"
            result = f"<p>{original}</p>{manual}"
            for count in (0, 16):
                for row in rows:
                    row["robust"] = count
                with (folder / filename).open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
                result = notes("008", folder, result)
                self.assertIn(f"Hosted models scored {4 * count}/64", result)
                self.assertIn(f"Local models scored {6 * count}/96", result)
                self.assertTrue(result.endswith(manual))
                edited = result.replace("Hosted models scored", "Editorial text")
                self.assertEqual(notes("008", folder, edited), edited)
                manual_result = result.replace(f"{4 * count}/64", "7/64")
                self.assertEqual(notes("008", folder, manual_result), manual_result)


if __name__ == "__main__":
    unittest.main()
