"""Exercise the complete data-only path without changing any published evidence."""

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_replay
import experiment_data as data
from experiment_index import index_summaries
from lab_pages import lab_pages
from sync_readme_shares import ROOT, SOURCES, plan_changes, sync_readmes


class Publication(unittest.TestCase):
    def setUp(self):
        self.root = (
            Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "copy"
        )
        data.copy_inputs(ROOT, self.root)
        self.docs = self.root / "docs"
        self.home = self.docs / "index.html"
        self.en = self.root / "README.md"
        self.ru = self.root / "README.ru.md"
        self.source = self.docs / "lab/experiment001.jsonl"
        self.summary = self.source.with_name("summary.csv")
        self.lab = self.source.with_name("index.html")

    def edit_one_response(self):
        # Valid, self-consistent observation under the original scoring protocol.
        sys.path.insert(0, str(ROOT))
        try:
            from experiment001.protocol import CASES, score
        finally:
            sys.path.pop(0)
        rows = self.source.read_text().splitlines()
        for i, line in enumerate(rows):
            row = json.loads(line)
            if row["arm"] != "base":
                continue
            index = next(i for i, case in enumerate(CASES) if case[0] == row["case"])
            answer = "A" if row["passed"] else row["expected"]
            row.update(score(index, row["repeat"] - 1, row["arm"], answer))
            rows[i] = json.dumps(row, sort_keys=True, separators=(",", ":"))
            self.source.write_text("\n".join(rows) + "\n")
            return
        self.fail("Missing base design")

    def test_data_only_updates_all_surfaces_then_skips_replay(self):
        from findings_early import finding

        previous = finding("001", self.lab.parent)
        self.edit_one_response()
        before = index_summaries(self.home.read_text())
        evidence = data.digest(self.source)
        replay = data.replay
        with patch.object(
            data, "replay", side_effect=lambda stage: replay(stage, ("001",))
        ):
            sync_readmes(self.root)
        self.assertEqual(evidence, data.digest(self.source))
        en, ru = finding("001", self.lab.parent)
        self.assertNotEqual(previous, (en, ru))
        self.assertIn(en, self.lab.read_text())
        self.assertIn(en, self.en.read_text())
        self.assertIn(ru, self.ru.read_text())
        self.assertEqual(
            index_summaries(self.home.read_text()), {**before, "001": (en, ru)}
        )
        self.assertFalse(
            any(data.changed(self.root, data.inventory(self.root)).values())
        )
        self.assertEqual(plan_changes(self.root, lab_pages(self.docs), None), {})
        with patch.object(data, "replay", side_effect=AssertionError("second replay")):
            sync_readmes(self.root)

    def test_contradictory_summary_stops_the_batch_before_any_write(self):
        self.summary.write_text("unreproducible\n")
        paths = [
            self.home,
            self.lab,
            self.en,
            self.ru,
            self.root / SOURCES,
            self.root / data.DATA,
            self.summary,
            self.source,
        ]
        before = [data.digest(path) for path in paths]
        replay = data.replay
        with patch.object(
            data, "replay", side_effect=lambda stage: replay(stage, ("001",))
        ):
            with self.assertRaisesRegex(ValueError, "summary.csv"):
                sync_readmes(self.root)
        self.assertEqual(before, [data.digest(path) for path in paths])

    def test_all_registered_findings_render_twice_and_keep_their_numbers(self):
        pages = {p.number: p for p in lab_pages(self.docs).values()}
        saved = data.inventory(self.root)
        # Simulate a different prior result even if a real lab already has
        # its current generated finding plus an independently edited homepage.
        previous = json.loads((self.root / SOURCES).read_text())
        findings = {}
        for number in saved:
            workflow = (ROOT / f".github/workflows/experiment{number}.yml").read_text()
            commands = re.findall(
                rf"run: python3 experiment{number}/(\w+)\.py", workflow
            )
            self.assertEqual(commands, data.SPECIAL.get(number, "replay").split())
            findings[number] = data.update_page(pages[number])
            previous[number].update({"finding": "Old.", "finding-ru": "Было."})
        (self.root / SOURCES).write_text(json.dumps(previous))
        sync_readmes(self.root)
        current = index_summaries(self.home.read_text())
        for page in lab_pages(self.docs).values():
            if page.number not in saved:
                continue
            n = page.number
            self.assertEqual(current[n], findings[n])
            self.assertEqual(
                (page.field("finding"), page.field("finding-ru")), findings[n]
            )
            data.update_page(page)
            self.assertEqual((page.folder / "index.html").read_text(), page.source)

    def test_individual_ci_only_accepts_pending_derivatives_on_main(self):
        group = data.inventory(self.root)["001"]
        paths = {"docs/lab/summary.csv"}
        with (
            patch.object(check_replay, "ROOT", self.root),
            patch.dict(
                os.environ, GITHUB_REF="refs/heads/main", GITHUB_EVENT_NAME="push"
            ),
        ):
            self.assertFalse(check_replay.pending_replay(group, paths))
            self.edit_one_response()
            with patch.object(
                check_replay, "git", return_value=self.summary.read_bytes()
            ):
                self.assertTrue(check_replay.pending_replay(group, paths))
                self.assertFalse(
                    check_replay.pending_replay(group, {"docs/lab/index.html"})
                )
                with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request"):
                    self.assertFalse(check_replay.pending_replay(group, paths))
            with patch.object(check_replay, "git", return_value=b"manual edit"):
                self.assertFalse(check_replay.pending_replay(group, paths))

    def test_006_only_derived_selection_hits_can_follow_005(self):
        before = (self.root / data.TESTS).read_bytes()
        after = re.sub(
            rb'"selection_hits": ([0-4])',
            lambda m: b'"selection_hits": ' + (b"1" if m[1] == b"0" else b"0"),
            before,
            count=1,
        )
        self.assertNotEqual(before, after)
        self.assertTrue(data.only_selection_hits(before, after))
        self.assertFalse(
            data.only_selection_hits(before, after.replace(b'"model"', b'"other"', 1))
        )
        self.assertFalse(
            data.only_selection_hits(
                before, after.replace(b'"selection_hits": 0', b'"selection_hits": 5')
            )
        )


if __name__ == "__main__":
    unittest.main()
