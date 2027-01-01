"""Exercise automatic registration in disposable copies of the published lab."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

import check_replay
import experiment_data as data
from experiment_index import index_summaries
from lab_pages import lab_pages
from replay_registry import default_method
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
        self.counts = folder / f"{stem}-counts.json"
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
            self.counts,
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

    def tracked(self):
        return {
            p.relative_to(self.root).as_posix()
            for p in self.root.rglob("*")
            if p.is_file()
        }

    def publish(self, tracked, previous, *changes):
        stdout = io.TextIOWrapper(io.BytesIO())
        with (
            patch.object(check_replay, "ROOT", self.root),
            patch.object(
                check_replay,
                "git",
                side_effect=[
                    "\0".join(changes).encode(),
                    "\0".join(tracked).encode(),
                    previous,
                    previous,  # Initial publication may add both a script and a plan.
                ],
            ),
            patch("sys.stdout", stdout),
        ):
            check_replay.main("--publish")
        return stdout.buffer.getvalue().decode().strip("\0").split("\0")

    def test_publish_includes_new_outputs_only_from_the_verified_inventory(self):
        self.method.write_text(self.replay)
        tracked = self.tracked()
        previous = (self.root / data.DATA).read_bytes()
        sync_readmes(self.root)
        self.results.with_name("scratch.json").write_text("{}")
        self.assertEqual(
            self.publish(tracked, previous),
            sorted(str(p.relative_to(self.root)) for p in (self.finding, self.results)),
        )

    def test_page_can_arrive_before_its_data(self):
        self.source.unlink()
        tracked = self.tracked()
        previous = (self.root / data.DATA).read_bytes()
        sync_readmes(self.root)
        self.assertNotIn(self.number, data.inventory(self.root))
        self.assertEqual(
            self.publish(tracked, previous), [f"experiment{self.number}/replay.py"]
        )
        self.assertEqual(
            self.method.read_bytes(),
            default_method(self.page.parent.relative_to(self.root)),
        )
        self.assertEqual(
            index_summaries(self.home.read_text())[self.number],
            ("Score test.", "Проверка балла."),
        )
        staged = self.root.parent / "with-pending-script"
        data.copy_inputs(self.root, staged)
        self.assertEqual(
            (staged / self.method.relative_to(self.root)).read_bytes(),
            self.method.read_bytes(),
        )
        self.source.write_text('{"answer": 3}\n')
        self.method.write_text(self.replay)
        sync_readmes(self.root)
        self.assert_score(6)

    def test_generate_register_and_replay_with_no_experiment_directory(self):
        self.method.parent.rmdir()
        self.source.write_text(
            '{"model":"first","arm":"test","id":1,"correct":true}\n'
            '{"model":"second","arm":"test","id":1,"correct":false}\n'
        )
        tracked = self.tracked()
        previous = (self.root / data.DATA).read_bytes()
        sync_readmes(self.root)
        script = self.method.read_bytes()
        self.assertEqual(
            script, default_method(self.page.parent.relative_to(self.root))
        )
        group = data.inventory(self.root)[self.number]
        self.assertEqual(
            group["inputs"][f"experiment{self.number}/replay.py"],
            data.digest(self.method),
        )
        summary = json.loads(self.counts.read_text())
        self.assertEqual(summary["total"], {"records": 2, "true": 1})
        self.assertEqual([g["true"] for g in summary["groups"]], [1, 0])
        self.assertIn("1 of 2", self.en.read_text())
        (self.method.parent / "other.py").write_text("print('unrelated')")
        self.assertEqual(
            set(self.publish(tracked, previous, str(data.DATA))),
            {
                str(p.relative_to(self.root))
                for p in (self.method, self.finding, self.counts)
            }
            | {str(data.DATA)},
        )
        before = self.snapshot()
        sync_readmes(self.root)
        self.assertEqual(before, self.snapshot())
        self.source.write_text(self.source.read_text().replace("false", "true"))
        sync_readmes(self.root)
        self.assertEqual(self.method.read_bytes(), script)
        en, ru = index_summaries(self.home.read_text())[self.number]
        self.assertIn("2 of 2", en)
        self.assertIn("2 из 2", ru)
        self.assertIn(en, self.en.read_text())
        self.assertIn(ru, self.ru.read_text())
        self.assertIn(en, self.page.read_text())
        self.assertIn(ru, self.page.read_text())

    def test_publish_rejects_modified_template_even_with_matching_inventory(self):
        tracked = self.tracked()
        previous = (self.root / data.DATA).read_bytes()
        self.source.write_text('{"passed": true}\n')
        sync_readmes(self.root)
        self.method.write_text(self.method.read_text() + "\nprint('extra')\n")
        saved = data.inventory(self.root)
        saved[self.number]["inputs"][f"experiment{self.number}/replay.py"] = (
            data.digest(self.method)
        )
        (self.root / data.DATA).write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, "Unverified replay script"):
            self.publish(tracked, previous, str(data.DATA))

    def test_new_event_format_from_bilingual_page_then_data_and_protocol_only_edits(
        self,
    ):
        self.page.write_text(
            self.page.read_text()
            + '<p data-ru="Измеряем медиану attempts.wait_ms по моделям.">'
            "We measure the median attempts.wait_ms by model.</p>"
        )
        self.source.write_text(
            '{"model":"A","correct":true,"attempts":[{"wait_ms":5},{"wait_ms":25}]}\n'
            '{"model":"B","correct":false,"attempts":[{"wait_ms":40}]}\n'
        )
        tracked = self.tracked()
        previous = (self.root / data.DATA).read_bytes()
        sync_readmes(self.root)
        self.assertIn(
            str(self.method.relative_to(self.root)),
            self.publish(tracked, previous, str(data.DATA)),
        )
        script = self.method.read_bytes()
        self.assertNotIn(b"attempts.wait_ms", script)

        def check(total, label):
            counts = json.loads(self.counts.read_text())
            self.assertEqual(counts["metric"], "described")
            self.assertEqual(
                counts["total"],
                {
                    "records": 2,
                    "events": 3,
                    "included": 3,
                    "value": total,
                },
            )
            self.assertEqual(counts["calculation"]["events"], "attempts")
            self.assertEqual(counts["calculation"]["group_by"], ["model"])
            en, ru = index_summaries(self.home.read_text())[self.number]
            self.assertIn(label, en)
            for text, readme in ((en, self.en), (ru, self.ru)):
                self.assertIn(str(total), text)
                self.assertIn(text, self.page.read_text())
                self.assertIn(text.replace("_", "&#95;"), readme.read_text())
            self.assertEqual(script, self.method.read_bytes())
            before = self.snapshot()
            sync_readmes(self.root)
            self.assertEqual(before, self.snapshot())
            return counts

        counts = check(25, "Median")
        self.assertEqual([g["value"] for g in counts["groups"]], [15, 40])
        self.source.write_text(self.source.read_text().replace("25", "30"))
        sync_readmes(self.root)
        check(30, "Median")
        self.page.write_text(
            self.page.read_text()
            .replace("median", "mean")
            .replace("медиану", "среднее")
        )
        sync_readmes(self.root)
        check(25, "Mean")

    def test_late_metric_sources_and_rollback_on_conflicting_or_removed_definition(
        self,
    ):
        self.source.write_text(
            '{"cost":2,"correct":false}\n{"cost":8,"correct":true}\n'
        )
        sync_readmes(self.root)
        self.assertEqual(json.loads(self.counts.read_text())["metric"], "correct")
        protocol = self.method.with_name("PROTOCOL.md")
        protocol.write_text("## Primary metric\n\nMean cost.\n")
        sync_readmes(self.root)
        self.assertIn("Mean cost was 5", self.en.read_text())
        protocol.write_text("Основная метрика — максимум cost.\n")
        sync_readmes(self.root)
        self.assertIn("Maximum cost was 8", self.en.read_text())
        before = self.snapshot()
        readme = self.method.with_name("README.md")
        for description in (
            "Metric: mean(cost).",
            "Metric: __import__('os').getcwd().",
            "Secondary metric: sum(missing).",
            "Secondary metric: count() where cost < 0.",
        ):
            with self.subTest(description=description):
                readme.write_text(description)
                with self.assertRaises(ValueError):
                    sync_readmes(self.root)
                self.assertEqual(before, self.snapshot())
        readme.unlink()
        protocol.unlink()
        with self.assertRaisesRegex(ValueError, "Lost the declared"):
            sync_readmes(self.root)
        self.assertEqual(before, self.snapshot())

    def test_bad_input_or_conflicting_finding_leaves_no_script_or_output(self):
        for source in ('{"correct":true,"correct":false}', "", '{"hit":true}'):
            self.source.write_text(source)
            self.finding.write_text('{"en":"Conflicting finding."}\n')
            before = self.snapshot()
            with self.assertRaises(ValueError):
                sync_readmes(self.root)
            self.assertEqual(self.snapshot(), before)
            self.assertFalse(self.method.exists())

    def test_infer_free_text_once_reuse_offline_and_recheck_changed_method(self):
        protocol = self.method.with_name("PROTOCOL.md")
        protocol.write_text("Divide total tokens by total seconds for each model.")
        self.source.write_text(
            '{"model":"a","tokens":10,"seconds":2}\n'
            '{"model":"b","tokens":50,"seconds":3}\n'
        )
        plan = self.method.with_name("replay-plan.json")
        old_inventory = (self.root / data.DATA).read_bytes()
        tracked = self.tracked()

        def proposal(passages, rows):
            i = next(i for i, (p, _) in enumerate(passages, 1) if p == "PROTOCOL.md")
            expr = (
                "sum(tokens) / sum(seconds)"
                if "total tokens by" in passages[i - 1][1]
                else "sum(seconds) / sum(tokens)"
            )
            return {"source": i, "expression": expr, "group_by": ["model"], "where": ""}

        proposer = Mock(side_effect=proposal)
        sync_readmes(self.root, proposer=proposer)
        self.assertEqual(proposer.call_count, 1)
        self.assertEqual(json.loads(self.counts.read_text())["total"]["value"], 12)
        frozen = plan.read_bytes()
        script = self.method.read_bytes()
        self.assertNotIn(b"sum(tokens)", script)
        name = str(plan.relative_to(self.root))
        self.assertIn(name, data.inventory(self.root)[self.number]["inputs"])
        self.assertIn(name, self.publish(tracked, old_inventory, str(data.DATA)))
        sync_readmes(self.root, proposer=proposer)
        self.source.write_text(self.source.read_text().replace("50", "60"))
        sync_readmes(self.root)
        self.assertEqual(json.loads(self.counts.read_text())["total"]["value"], 14)
        self.assertIn("14", self.en.read_text())
        self.assertIn("14", self.ru.read_text())
        self.assertEqual(plan.read_bytes(), frozen)
        self.assertEqual(proposer.call_count, 1)
        protocol.write_text("Divide total seconds by total tokens for each model.")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "stale"):
            sync_readmes(self.root)
        self.assertEqual(self.snapshot(), before)
        sync_readmes(self.root, proposer=proposer)
        self.assertEqual(proposer.call_count, 2)
        self.assertEqual(self.method.read_bytes(), script)
        self.assertNotEqual(plan.read_bytes(), frozen)
        self.assertAlmostEqual(
            json.loads(self.counts.read_text())["total"]["value"], 1 / 14
        )
        self.source.write_text(self.source.read_text().replace("tokens", "bad"))
        before = self.snapshot()
        with self.assertRaises(ValueError):
            sync_readmes(self.root, proposer=proposer)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(proposer.call_count, 2)

    def test_local_model_only_after_recognition_misses(self):
        proposer = Mock(side_effect=AssertionError("unexpected inference"))
        self.source.write_text('{"correct":true,"x":2}\n')
        sync_readmes(self.root, proposer=proposer)
        protocol = self.method.with_name("PROTOCOL.md")
        protocol.write_text("Primary metric: mean(x).")
        sync_readmes(self.root, proposer=proposer)
        self.assertIn("Mean x was 2", self.en.read_text())
        before = self.snapshot()
        for text in (
            "Metric: sum(missing).",
            "Metric: mean(x) / 0.",
            "Metric: sum(x). Metric: mean(x).",
            "Metric: __import__('sys').",
        ):
            protocol.write_text(text)
            with self.assertRaises(ValueError):
                sync_readmes(self.root, proposer=proposer)
            self.assertEqual(before, self.snapshot())
        proposer.assert_not_called()

    def test_late_inference_abstention_and_new_evidence(self):
        plan = self.method.with_name("replay-plan.json")
        sync_readmes(self.root)
        self.assertFalse(plan.exists())
        abstain = Mock(return_value=None)
        sync_readmes(self.root, proposer=abstain)
        sync_readmes(self.root, proposer=abstain)
        abstain.assert_called_once()
        self.assertIsNone(json.loads(plan.read_text())["proposal"])
        self.assertFalse(self.finding.exists())
        protocol = self.method.with_name("PROTOCOL.md")
        protocol.write_text("Primary metric: take the average of the answer values.")
        before = self.snapshot()
        original = plan.read_bytes()
        for candidate in (
            None,
            {
                "source": 1,
                "expression": "__import__('sys')",
                "where": "",
                "group_by": [],
            },
        ):
            with self.assertRaises(ValueError):
                sync_readmes(self.root, proposer=Mock(return_value=candidate))
            self.assertEqual(before, self.snapshot())
            self.assertEqual(plan.read_bytes(), original)
        sync_readmes(
            self.root,
            proposer=Mock(
                return_value={
                    "source": 1,
                    "expression": "mean(answer)",
                    "where": "",
                    "group_by": [],
                }
            ),
        )
        self.assertIn("Mean answer was 3", self.en.read_text())

    def test_author_method_never_calls_model(self):
        self.method.write_text(self.replay)
        sync_readmes(
            self.root, proposer=Mock(side_effect=AssertionError("unexpected inference"))
        )
        self.assert_score(6)

    def test_ambiguous_metric_counts_records_without_replacing_authored_copy(self):
        self.source.write_text('{"correct":true,"hit":false}\n')
        sync_readmes(self.root)
        self.assertTrue(self.method.is_file())
        self.assertEqual(json.loads(self.counts.read_text())["total"], {"records": 1})
        self.assertNotIn('id="finding"', self.page.read_text())
        self.assertEqual(
            index_summaries(self.home.read_text())[self.number],
            ("Score test.", "Проверка балла."),
        )

    def test_rotated_choices_pick_up_late_answer_key_then_follow_data_edits(self):
        choices = [
            dict(
                model="new",
                backend="local",
                revision="v1",
                interface="letter",
                id=f"case-{i}",
                input_tokens=20,
                output_tokens=1,
                code="ADCB"[i],
            )
            for i in range(4)
        ]
        self.source.write_text("".join(json.dumps(row) + "\n" for row in choices))
        self.cases.unlink()
        sync_readmes(self.root)
        script = self.method.read_bytes()
        self.assertFalse(self.finding.exists())
        self.cases.write_text(
            json.dumps(
                {
                    "id": "case",
                    "tests": ["one", "two", "three", "four"],
                    "expected": "one",
                    "before": ["failure", "pass", "pass", "pass"],
                    "after": ["pass"] * 4,
                }
            )
        )
        sync_readmes(self.root)
        self.assertIn(
            str(self.cases.relative_to(self.root)),
            data.inventory(self.root)[self.number]["inputs"],
        )
        self.assertEqual(json.loads(self.counts.read_text())["total"]["robust"], 1)
        choices[2]["code"] = "A"
        self.source.write_text("".join(json.dumps(row) + "\n" for row in choices))
        sync_readmes(self.root)
        self.assertEqual(self.method.read_bytes(), script)
        total = json.loads(self.counts.read_text())["total"]
        self.assertEqual((total["original"], total["robust"]), (1, 0))
        en, ru = index_summaries(self.home.read_text())[self.number]
        self.assertIn("0/1", en)
        self.assertIn("0 из 1", ru)
        self.assertIn(en, self.en.read_text())
        self.assertIn(ru, self.ru.read_text())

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
