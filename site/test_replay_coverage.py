"""Exercise the generated scripts as new experiments, without the author replays."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from experiment_data import BUILTINS, DATA, copy_inputs, digest, inventory
from experiment_index import index_summaries
from lab_pages import lab_pages
from sync_readme_shares import ROOT, sync_readmes
from translate_ru import validate


PROTOCOLS = {
    "004": "release_detection",
    "005": "test_selection",
    "006": "test_reproduction",
    "007": "test_repair",
    "010": "robust_joint",
    "011": "flagged_pass",
    "012": "observed_recovery",
    "013": "guardrail_review",
    "020": "ranking_reversals",
    "021": "held_out_selection",
}


class ReplayCoverage(unittest.TestCase):
    def test_standalone_replays_under_new_numbers(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "copy"
        copy_inputs(ROOT, root)
        existing = inventory(root)
        last = max(int(p.number) for p in lab_pages(root / "docs").values() if p.number)
        cloned = {}
        for offset, old in enumerate(reversed(BUILTINS), 1):
            source = next(
                ROOT / f
                for f in existing[old]["inputs"]
                if f.endswith(f"/experiment{old}.jsonl")
            )
            n = f"{last + offset:03d}"
            stem = f"experiment{n}"
            folder = root / "docs/lab" / f"replay-{uuid4().hex}"
            folder.mkdir()
            (folder / "index.html").write_text(
                f"<div>Agent Anvil / Experiment {n}</div>"
                f'<h1 data-ru="Проверка {n}">Replica {n}</h1>'
            )
            shutil.copyfile(source, folder / f"{stem}.jsonl")
            if old == "005":
                shutil.copyfile(
                    source.with_name("experiment005-cases.jsonl"),
                    folder / f"{stem}-cases.jsonl",
                )
            cloned[old] = (n, folder, source)

        sync_readmes(root)
        registry = inventory(root)
        homepage = index_summaries((root / "docs/index.html").read_text())
        readmes = [(root / name).read_text() for name in ("README.md", "README.ru.md")]
        for old, (n, folder, original) in cloned.items():
            with self.subTest(protocol=old, new_number=n):
                stem = f"experiment{n}"
                raw = folder / f"{stem}.jsonl"
                self.assertEqual(digest(raw), digest(original))
                # Neither a score table nor any of the original replay scripts
                # can be an input to the generated method.
                allowed = {f"{stem}/replay.py", str(raw.relative_to(root))}
                if old == "005":
                    allowed.add(str(folder.relative_to(root) / f"{stem}-cases.jsonl"))
                if old == "007":
                    allowed.add("docs/lab/missing-test/experiment006.jsonl")
                self.assertEqual(set(registry[n]["inputs"]), allowed)
                counts = json.loads((folder / f"{stem}-counts.json").read_text())
                if old in PROTOCOLS:
                    self.assertEqual(counts["metric"], PROTOCOLS[old])
                else:
                    self.assertIn(counts["metric"], ("correct", "passed", "hit"))
                self.assertEqual(
                    counts["total"]["records"], len(raw.read_text().splitlines())
                )
                note = json.loads((folder / f"{stem}-finding.json").read_text())
                pair = note["en"], note["ru"]
                validate([pair[0]], [pair[1]])
                self.assertEqual(homepage[n], pair)
                for text, document in zip(pair, readmes):
                    self.assertIn(text, document)
        before = (root / DATA).read_bytes()
        sync_readmes(root)
        self.assertEqual((root / DATA).read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
