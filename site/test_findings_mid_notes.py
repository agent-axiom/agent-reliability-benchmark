"""Legacy supporting notes should update repeatedly without rewriting editorial copy."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from findings_mid_notes import EXAMPLES, notes
from lab_pages import lab_pages


class ReplayNotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        docs = Path(__file__).resolve().parents[1] / "docs"
        cls.folders = {p.number: p.folder for p in lab_pages(docs).values()}

    def test_examples_keep_their_destinations_and_change_only_once(self):
        for number, (original, replacement) in EXAMPLES.items():
            with self.subTest(number=number):
                folder = self.folders[number]
                html = (folder / "index.html").read_text(encoding="utf-8")
                first = notes(number, folder, html)
                if original in " ".join(html.split()):
                    self.assertIn(replacement, first)
                self.assertEqual(notes(number, folder, first), first)
                links = re.compile(r'href="([^"]+)"')
                self.assertEqual(links.findall(first), links.findall(html))

    def test_subgroup_copy_tracks_the_next_replay_but_preserves_manual_edits(self):
        folder = self.folders["015"]
        html = (
            '<p class="note">At standard prices the four hosted models lost 5.22 units per correct '
            "resolution when choosing for themselves. Always probing the proposed test reduced "
            "that to 3.89. On the six local configurations it rose from 33.14 to 53.77.</p>"
        )
        table = "experiment015-scores.jsonl"
        rows = [json.loads(line) for line in (folder / table).read_text().splitlines()]
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            for count in (1, 2):
                for r in rows:
                    if r["arm"] == "standard":
                        r["correct"] = count
                (dest / table).write_text(
                    "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
                )
                html = notes("015", dest, html)
                self.assertIn(f"agents resolved {4 * count} of", html)
                self.assertIn(f"and {6 * count} of", html)
            edited = html.replace("agents resolved 8 of", "agents resolved 5 of")
            self.assertEqual(notes("015", dest, edited), edited)

    def test_unmanaged_paragraphs_survive(self):
        manual = "<p>Reviewed after a second run. " + EXAMPLES["014"][0] + "</p>"
        self.assertEqual(notes("014", self.folders["014"], manual), manual)


if __name__ == "__main__":
    unittest.main()
