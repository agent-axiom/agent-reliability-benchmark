"""Exercise the publication boundary for a generated replay input without Git."""

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import check_replay
import experiment_data
from replay_registry import default_method, digest


class PublishPlan(unittest.TestCase):
    number = "101"
    folder = Path("docs/lab/plan")
    page = "docs/lab/plan/index.html"
    raw = "docs/lab/plan/experiment101.jsonl"
    counts = "docs/lab/plan/experiment101-counts.json"
    script = "experiment101/replay.py"
    plan = "experiment101/replay-plan.json"
    data = str(experiment_data.DATA)

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / self.folder).mkdir(parents=True)
        (self.root / "experiment101").mkdir()
        (self.root / "site").mkdir()
        (self.root / self.page).write_text("<div>Agent Anvil / Experiment 101</div>")
        (self.root / self.raw).write_text('{"score": 3}\n')
        (self.root / self.script).write_bytes(default_method(self.folder))
        (self.root / self.plan).write_text('{"expression": "mean(score)"}\n')
        (self.root / self.counts).write_text('{"metric": "described"}\n')
        self.group = {
            "inputs": {
                name: digest(self.root / name) for name in (self.script, self.raw)
            },
            "outputs": {self.counts: digest(self.root / self.counts)},
        }
        self.previous = {self.number: {"inputs": self.group["inputs"].copy()}}
        self.group["inputs"][self.plan] = digest(self.root / self.plan)
        self.tracked = {self.page, self.raw, self.script, self.counts, self.data}
        self.changes = {self.data}
        self.prior = b'{"expression": "median(score)"}\n'
        self.git = Mock(side_effect=self.read_git)
        self.validate = Mock()
        self.output = io.BytesIO()

    def read_git(self, *args):
        if args == ("diff", "--name-only", "-z", "HEAD", "--"):
            return "\0".join(self.changes).encode()
        if args == ("ls-files", "-z", "--"):
            return "\0".join(self.tracked).encode()
        if args == ("show", f"HEAD:{self.data}"):
            return json.dumps(self.previous).encode()
        if args == ("show", f"HEAD:{self.plan}"):
            return self.prior
        self.fail(f"Unexpected Git command: {args}")

    def publish(self):
        (self.root / self.data).write_text(json.dumps({self.number: self.group}))
        with (
            patch.object(experiment_data, "BUILTINS", ()),
            patch.object(check_replay, "ROOT", self.root),
            patch.object(check_replay, "git", self.git),
            patch("replay_inference.validate_publication", self.validate),
            patch("sys.stdout", SimpleNamespace(buffer=self.output)),
        ):
            check_replay.main("--publish")
        return self.output.getvalue()

    def assert_paths(self, *paths):
        self.assertEqual(
            self.publish(), b"".join(p.encode() + b"\0" for p in sorted(paths))
        )

    def replacement(self):
        self.tracked.add(self.plan)
        self.changes.add(self.plan)
        self.previous[self.number]["inputs"][self.plan] = hashlib.sha256(
            self.prior
        ).hexdigest()

    def test_first_registration_with_new_template_and_plan(self):
        self.previous = {}
        self.tracked.remove(self.script)
        self.tracked.remove(self.counts)
        (self.root / "experiment101/notes.json").write_text("{}")
        self.assert_paths(self.script, self.plan, self.counts, self.data)
        self.validate.assert_called_once_with(
            self.root, self.number, self.folder, self.group, None
        )

    def test_late_plan_for_an_existing_registration(self):
        self.assert_paths(self.plan, self.data)
        self.validate.assert_called_once_with(
            self.root, self.number, self.folder, self.group, None
        )

    def test_replacement_passes_verified_previous_bytes(self):
        self.replacement()
        self.assert_paths(self.plan, self.data)
        self.validate.assert_called_once_with(
            self.root, self.number, self.folder, self.group, self.prior
        )

    def test_unchanged_plan_needs_no_extra_git_queries(self):
        self.tracked.add(self.plan)
        self.changes.clear()
        self.assert_paths()
        self.assertEqual(self.git.call_count, 2)
        self.validate.assert_not_called()

    def test_untracked_plan_outside_inputs_is_not_published(self):
        del self.group["inputs"][self.plan]
        self.assert_paths(self.data)
        self.assertEqual(self.git.call_count, 2)
        self.validate.assert_not_called()

    def test_cannot_overwrite_an_unregistered_or_manually_edited_plan(self):
        self.tracked.add(self.plan)
        self.changes.add(self.plan)
        with self.assertRaisesRegex(ValueError, "Unregistered replay plan"):
            self.publish()
        self.replacement()
        self.prior += b" "
        with self.assertRaisesRegex(ValueError, "Edited replay plan"):
            self.publish()
        self.validate.assert_not_called()

    def test_missing_previously_registered_plan_is_not_a_new_plan(self):
        self.replacement()
        self.tracked.remove(self.plan)
        self.changes.remove(self.plan)
        with self.assertRaisesRegex(ValueError, "Missing replay plan"):
            self.publish()
        self.validate.assert_not_called()

    def test_requires_new_inventory_and_tracked_sources(self):
        self.changes.clear()
        with self.assertRaisesRegex(ValueError, "Incomplete replay plan"):
            self.publish()
        self.changes.add(self.data)
        protocol = "experiment101/PROTOCOL.md"
        (self.root / protocol).write_text("Primary metric: mean(score).")
        self.tracked.add(protocol)
        for name in (self.page, self.raw, protocol):
            with self.subTest(name=name):
                self.tracked.remove(name)
                with self.assertRaisesRegex(ValueError, "Incomplete replay plan"):
                    self.publish()
                self.tracked.add(name)
        self.validate.assert_not_called()

    def test_rejects_unverified_inputs_and_legacy_plan_edits(self):
        self.replacement()
        with patch.object(check_replay, "BUILTINS", (self.number,)):
            with self.assertRaisesRegex(ValueError, "Unverified file changes"):
                self.publish()
        self.changes.add(self.raw)
        with self.assertRaisesRegex(ValueError, "Unverified file changes"):
            self.publish()
        self.assertEqual(self.output.getvalue(), b"")

    def test_modified_plan_after_registration_cannot_be_published(self):
        (self.root / self.plan).write_text("{}")
        with self.assertRaisesRegex(ValueError, "Unverified file changes"):
            self.publish()
        self.assertEqual(self.output.getvalue(), b"")

    def test_failed_full_validation_emits_no_paths(self):
        self.validate.side_effect = ValueError("Wrong plan source")
        with self.assertRaisesRegex(ValueError, "Wrong plan source"):
            self.publish()
        self.assertEqual(self.output.getvalue(), b"")


if __name__ == "__main__":
    unittest.main()
