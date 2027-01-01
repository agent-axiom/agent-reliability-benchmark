"""Exercise automatic registration in disposable copies of the published lab."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import check_replay
import experiment_data as data
from experiment_index import index_summaries
from lab_pages import lab_pages
from sync_readme_shares import ROOT, SOURCES, sync_readmes


REPLAY = """\
import json
from pathlib import Path

stem = Path(__file__).parent.name
folder = Path("docs/lab/weighted-test")
answer = json.loads((folder / f"{stem}.jsonl").read_text())["answer"]
weight = json.loads((folder / f"{stem}-cases.jsonl").read_text())["weight"]
score = answer * weight
results = folder / f"{stem}-results.jsonl"
results.write_text(json.dumps({"score": score}) + "\\n")
finding = {"en": f"Weighted score of {score}.", "ru": f"Взвешенный балл равен {score}."}
(folder / f"{stem}-finding.json").write_text(json.dumps(finding))
"""


class Registration(unittest.TestCase):
    def setUp(self):
        self.root = (
            Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "copy"
        )
        data.copy_inputs(ROOT, self.root)
        docs = self.root / "docs"
        last = max(int(p.number) for p in lab_pages(docs).values() if p.number)
        self.number = f"{last + 1:03d}"
        stem = f"experiment{self.number}"
        self.method = self.root / stem / "replay.py"
        self.method.parent.mkdir()
        folder = docs / "lab" / f"weighted-{uuid4().hex}"
        folder.mkdir()
        self.replay = REPLAY.replace("weighted-test", folder.name)
        self.page = folder / "index.html"
        self.page.write_text(
            '<meta name="description" content="Score test." data-ru="Проверка балла.">'
            f"<div>Agent Anvil / Experiment {self.number}</div>"
            '<h1 data-ru="Какой балл?">What score?</h1><p>Weighted observations.</p>'
        )
        self.source = folder / f"{stem}.jsonl"
        self.cases = folder / f"{stem}-cases.jsonl"
        self.results = folder / f"{stem}-results.jsonl"
        self.finding = folder / f"{stem}-finding.json"
        self.source.write_text('{"answer": 3}\n')
        self.cases.write_text('{"weight": 2}\n')
        self.home = docs / "index.html"
        self.en = self.root / "README.md"
        self.ru = self.root / "README.ru.md"

    def snapshot(self):
        paths = (
            self.home,
            self.page,
            self.en,
            self.ru,
            self.root / SOURCES,
            self.root / data.DATA,
            self.source,
            self.cases,
            self.results,
            self.finding,
        )
        return {p: data.digest(p) for p in paths if p.exists()}

    def assert_score(self, score):
        en, ru = f"Weighted score of {score}.", f"Взвешенный балл равен {score}."
        self.assertEqual(json.loads(self.results.read_text()), {"score": score})
        self.assertEqual(index_summaries(self.home.read_text())[self.number], (en, ru))
        self.assertIn(en, self.en.read_text())
        self.assertIn(ru, self.ru.read_text())
        page = self.page.read_text()
        self.assertEqual(page.count('id="finding"'), 1)
        self.assertIn(en, page)
        self.assertIn(ru, page)

    def test_register_then_replay_changes_to_data_and_method(self):
        self.method.write_text(self.replay)
        sync_readmes(self.root)
        group = data.inventory(self.root)[self.number]
        for key, files in (
            ("inputs", (self.method, self.source, self.cases)),
            ("outputs", (self.results, self.finding)),
        ):
            self.assertEqual(
                group[key],
                {str(p.relative_to(self.root)): data.digest(p) for p in files},
            )
        self.assert_score(6)
        before = self.snapshot()
        sync_readmes(self.root)
        self.assertEqual(before, self.snapshot())
        self.source.write_text('{"answer": 4}\n')
        sync_readmes(self.root)
        self.assert_score(8)
        self.method.write_text(
            self.replay.replace("answer * weight", "answer * weight + 1")
        )
        sync_readmes(self.root)
        self.assert_score(9)

        self.results.write_text('{"score": 200}\n')
        before = self.snapshot()
        with self.assertRaises(ValueError):
            sync_readmes(self.root)
        self.assertEqual(before, self.snapshot())

    def test_reject_unstable_outputs_and_unrelated_writes_before_publication(self):
        before = self.snapshot()
        for extra in (
            'import time\nresults.write_text(json.dumps({"time": time.time_ns()}))',
            'Path("README.md").write_text("unexpected")',
            '(folder / f"{stem}.jsonl").write_text("{}")',
        ):
            with self.subTest(extra=extra):
                self.method.write_text(self.replay + extra)
                with self.assertRaises((ValueError, RuntimeError)):
                    sync_readmes(self.root)
                self.assertEqual(before, self.snapshot())

    def test_publish_includes_new_outputs_only_from_the_verified_inventory(self):
        tracked = [
            name for g in data.inventory(self.root).values() for name in g["outputs"]
        ]
        self.method.write_text(self.replay)
        sync_readmes(self.root)
        self.results.with_name("scratch.json").write_text("{}")
        stdout = io.TextIOWrapper(io.BytesIO())
        with (
            patch.object(check_replay, "ROOT", self.root),
            patch.object(
                check_replay, "git", side_effect=[b"", "\0".join(tracked).encode()]
            ),
            patch("sys.stdout", stdout),
        ):
            check_replay.main("--publish")
        names = stdout.buffer.getvalue().decode().strip("\0").split("\0")
        self.assertEqual(
            names,
            sorted(str(p.relative_to(self.root)) for p in (self.finding, self.results)),
        )

    def test_page_can_arrive_before_its_replay(self):
        sync_readmes(self.root)
        self.assertNotIn(self.number, data.inventory(self.root))
        self.assertEqual(
            index_summaries(self.home.read_text())[self.number],
            ("Score test.", "Проверка балла."),
        )
        self.method.write_text(self.replay)
        sync_readmes(self.root)
        self.assert_score(6)

    def test_follow_up_tracks_an_earlier_result_and_rebuilds_cases(self):
        self.method.write_text(self.replay)
        number = str(max(1000, int(self.number) + 1))
        stem = f"experiment{number}"
        folder = self.page.parent.with_name(f"follow-up-{uuid4().hex}")
        folder.mkdir()
        (folder / "index.html").write_text(
            f"<div>Agent Anvil / Experiment {number}</div>"
            '<h1 data-ru="Повторная проверка">Follow up</h1>'
        )
        (folder / f"{stem}.jsonl").write_text('{"limit": 7}\n')
        method = self.root / stem / "replay.py"
        method.parent.mkdir()
        control = self.results.relative_to(self.root).as_posix()
        method.write_text(f"""\
import json
from pathlib import Path
folder = Path('docs/lab/{folder.name}')
score = json.loads(Path('{control}').read_text())['score']
limit = json.loads((folder / '{stem}.jsonl').read_text())['limit']
(folder / '{stem}-cases.jsonl').write_text(json.dumps({{'score': score}}))
row = dict(model='test', hits=int(score >= limit), calls=1)
(folder / '{stem}-scores.jsonl').write_text(json.dumps(row))
""")
        for answer, hits in [(3, 0), (4, 1)]:
            self.source.write_text(json.dumps({"answer": answer}))
            sync_readmes(self.root)
            group = data.inventory(self.root)[number]
            self.assertIn(control, group["inputs"])
            self.assertIn(
                f"docs/lab/{folder.name}/{stem}-cases.jsonl", group["outputs"]
            )
            en, ru = index_summaries(self.home.read_text())[number]
            self.assertIn(f"{hits} of 1", en)
            self.assertIn(f"{hits} из 1", ru)

    def test_unknown_metric_keeps_authored_copy_but_blocks_stale_updates(self):
        self.method.write_text(self.replay.split("finding =")[0])
        sync_readmes(self.root)
        self.assertIn(self.number, data.inventory(self.root))
        self.assertNotIn('id="finding"', self.page.read_text())
        self.source.write_text('{"answer": 4}\n')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "finding.json"):
            sync_readmes(self.root)
        self.assertEqual(before, self.snapshot())

    def test_missing_or_symlinked_replay_cannot_replace_a_method(self):
        self.method.write_text(self.replay)
        sync_readmes(self.root)
        before = self.snapshot()
        other = self.method.with_name("other.py")
        self.method.rename(other)
        with self.assertRaises(ValueError):
            sync_readmes(self.root)
        self.method.symlink_to(other)
        with self.assertRaises(ValueError):
            sync_readmes(self.root)
        self.assertEqual(before, self.snapshot())


if __name__ == "__main__":
    unittest.main()
