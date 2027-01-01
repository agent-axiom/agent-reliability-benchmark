"""Regression tests for publishing and updating bilingual lab descriptions."""

import os
import tempfile
import unittest
from pathlib import Path

from build_assets import HOME_URL, build
from experiment_index import index_summaries
from lab_pages import START, END
from sync_readme_shares import SOURCES, sync_readmes
from translate_ru import translate, validate


class NewEntries(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.en = self.root / "README.md"
        self.ru = self.root / "README.ru.md"
        self.header = "# Benchmark\n\n[share-on-x]: https://example.org\n\n"
        for path in self.en, self.ru:
            path.write_text(self.header + "## Archive\n")

    def lab(self, slug, number, body):
        folder = self.docs / "lab" / slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(
            f"<title>Question? · Agent Anvil {number}</title>"
            f"<div>AGENT ANVIL / EXPERIMENT {number}</div>{body}"
        )
        return folder

    def test_homepage_and_readme_archives_rotate_together(self):
        home = self.docs / "index.html"
        home.write_text(f"<header>Brand</header>{START}\n{END}<footer>Links</footer>")
        for path in self.en, self.ru:
            path.write_text(f"{self.header}{START}\n\n{END}\n\n## Archive\n")
        self.lab(
            "old", "029", '<h1 data-ru="Что?">What?</h1><p data-ru="Ответ.">Answer.</p>'
        )
        sync_readmes(self.root)
        self.assertNotIn("<details>", home.read_text())
        self.ru.write_text(self.ru.read_text().replace("Ответ.", "Ручная правка."))
        self.lab("new/demo", "031", "<h1>Can A &amp; B tie?</h1><p>They tied.</p>")
        self.lab(
            "mid", "030", '<h1 data-ru="Зачем?">Why?</h1><p data-ru="Цель.">Goal.</p>'
        )

        def translate(parts):
            self.assertEqual(parts, ["Can A & B tie?", "They tied."])
            return ['Возможна ли "ничья" между A и B?', "Ничья."]

        sync_readmes(self.root, translate)
        for path in home, self.en, self.ru:
            current, rest = path.read_text().split("<details>")
            self.assertIn("031 · ", current)
            self.assertNotIn("030 · ", current)
            self.assertNotIn("031 · ", rest)
            self.assertLess(rest.index("030 · "), rest.index("029 · "))
            self.assertLess(rest.index("029 · "), rest.index("</details>"))
            self.assertLess(rest.index("</details>"), rest.index(END))
        self.assertIn("Ручная правка.", self.ru.read_text())
        self.assertIn("031 · Возможна ли &quot;ничья&quot;", home.read_text())
        self.assertIn("031 · Can A &amp; B tie?", home.read_text())
        self.assertIn("Предыдущие эксперименты (2)", home.read_text())
        self.assertEqual(home.read_text().count('href="lab/new/demo/"'), 1)
        paths = (home, self.en, self.ru)
        before = [p.read_bytes() for p in paths]
        sync_readmes(self.root)
        self.assertEqual(before, [p.read_bytes() for p in paths])
        output = self.root / "public"
        build(self.docs, output)
        self.assertEqual(home.read_bytes(), (output / "index.html").read_bytes())

    def published_archive(self):
        self.home = self.docs / "index.html"
        self.home.write_text(f"{START}\n{END}")
        for path in self.en, self.ru:
            path.write_text(f"{self.header}{START}\n\n{END}\n\n## Archive\n")
        self.lab(
            "new",
            "030",
            '<h1 data-ru="Новый">Latest</h1><p data-ru="Итог.">Result.</p>',
        )
        lab = self.lab(
            "archive/old",
            "001",
            '<meta name="description" content="Old copy." data-ru="Старый текст.">'
            '<h1 data-ru="Было">Old</h1><p id="finding">Won 2 times.</p>',
        )
        sync_readmes(self.root)
        self.outputs = [self.en, self.ru, self.home, self.root / SOURCES]
        return lab / "index.html"

    def test_edit_old_title_and_summary_preserves_data_links_and_translations(self):
        path = self.published_archive()
        for text, prefix, summary in (
            (self.en, "Experiment", "Old copy."),
            (self.ru, "Эксперимент", "Старый текст."),
        ):
            source = text.read_text().replace("**[001 ·", f"**[{prefix} 001 ·")
            source = source.replace(
                "archive/old/)**", "archive/old/?ref=docs#lab)** · [CSV](data)"
            )
            text.write_text(source.replace(summary, summary + " [Case](case)"))
        self.ru.write_text(self.ru.read_text().replace("Итог.", "Ручная правка."))
        path.write_text(
            path.read_text()
            .replace(">Old</h1>", ">A &amp; B?</h1>")
            .replace("Было", "А и Б?")
            .replace("Old copy.", "Won [3] &amp; tied.")
            .replace("Старый текст.", "Выиграли [3] раза.")
        )
        before = [p.read_bytes() for p in self.outputs]
        build(self.docs, self.root / "preview")
        self.assertEqual(before, [p.read_bytes() for p in self.outputs])
        sync_readmes(self.root)
        self.assertEqual(
            self.home.read_bytes(), (self.root / "preview/index.html").read_bytes()
        )
        for text, heading, result in (
            (self.en, "Experiment 001 · A &amp; B?", "Won &#91;3&#93; &amp; tied."),
            (self.ru, "Эксперимент 001 · А и Б?", "Выиграли &#91;3&#93; раза."),
        ):
            self.assertIn(heading, text.read_text())
            self.assertIn(result + " · [Case](case)", text.read_text())
            self.assertIn("?ref=docs#lab)** · [CSV](data)", text.read_text())
            self.assertEqual(text.read_text().count("%40abenchmar"), 2)
        self.assertIn("Ручная правка.", self.ru.read_text())
        self.assertIn(
            'data-ru="001 · А и Б?">001 · A &amp; B?</a>', self.home.read_text()
        )
        self.assertEqual(
            index_summaries(self.home.read_text())["001"],
            ("Won [3] & tied.", "Выиграли [3] раза."),
        )
        after = [p.read_bytes() for p in self.outputs]
        sync_readmes(self.root)
        self.assertEqual(after, [p.read_bytes() for p in self.outputs])

    def test_changed_finding_with_old_metadata_and_failed_translation(self):
        path = self.published_archive()
        path.write_text(path.read_text().replace("Won 2 times.", "Won 7 times."))
        before = [p.read_bytes() for p in self.outputs]
        with self.assertRaisesRegex(ValueError, "changed numbers"):
            sync_readmes(self.root, lambda parts: ["Победили 8 раз."])
        self.assertEqual(before, [p.read_bytes() for p in self.outputs])

        def translate(parts):
            self.assertEqual(parts, ["Won 7 times."])
            return ["Победили 7 раз."]

        sync_readmes(self.root, translate)
        self.assertIn("Won 7 times.", self.en.read_text())
        self.assertIn("Победили 7 раз.", self.ru.read_text())
        self.assertEqual(
            index_summaries(self.home.read_text())["001"],
            ("Won 7 times.", "Победили 7 раз."),
        )
        sync_readmes(self.root)  # No second translation.

    def test_only_translate_changed_fields_and_do_not_reuse_stale_russian(self):
        path = self.published_archive()
        path.write_text(path.read_text().replace(">Old</h1>", ">Revised</h1>"))

        def translate(parts):
            self.assertEqual(parts, ["Revised"])
            return ["Исправлено"]

        sync_readmes(self.root, translate)
        self.assertIn("001 · Исправлено", self.home.read_text())
        self.assertIn("001 · Исправлено", self.ru.read_text())
        self.assertIn("Старый текст.", self.ru.read_text())
        en = self.en.read_bytes()
        path.write_text(path.read_text().replace("Старый текст.", "Авторский перевод."))
        sync_readmes(self.root)
        self.assertEqual(en, self.en.read_bytes())
        self.assertIn("Авторский перевод.", self.ru.read_text())
        self.assertIn("Авторский перевод.", self.home.read_text())
        after = [p.read_bytes() for p in self.outputs]
        path.write_text(path.read_text() + "<style>p{color:red}</style>")
        sync_readmes(self.root)
        self.assertEqual(after, [p.read_bytes() for p in self.outputs])

    def test_status_text_is_not_a_description_and_a_new_finding_is_kept(self):
        path = self.published_archive()
        before = [p.read_bytes() for p in self.outputs]
        path.write_text(path.read_text() + '<p id="loading" role="status">Loading…</p>')
        sync_readmes(self.root)
        self.assertEqual(before, [p.read_bytes() for p in self.outputs])
        path.write_text(
            path.read_text()
            .replace("Won 2 times.", "Won 5 times.")
            .replace("Старый текст.", "Описание.")
        )
        sync_readmes(self.root, lambda parts: ["Победили 5 раз."])
        self.assertIn("Won 5 times.", self.en.read_text())
        self.assertIn("Победили 5 раз.", self.ru.read_text())
        path.write_text(
            path.read_text()
            .replace("Old copy.", "New sample.")
            .replace("Описание.", "Новая выборка.")
            .replace("Won 5 times.", "Won 8 times.")
        )
        sync_readmes(self.root, lambda parts: ["Победили 8 раз."])
        self.assertEqual(
            index_summaries(self.home.read_text())["001"],
            ("New sample. Won 8 times.", "Новая выборка. Победили 8 раз."),
        )
        self.assertIn("New sample. Won 8 times.", self.en.read_text())
        self.assertIn("Новая выборка. Победили 8 раз.", self.ru.read_text())

    def test_build_before_sync_adds_bilingual_link_without_touching_source(self):
        home = self.docs / "index.html"
        source = START + "\n" + END
        home.write_text(source)
        self.lab("demo", "029", "<h1>Who won?</h1><p>Result.</p>")
        output = self.root / "public"
        build(self.docs, output, lambda parts: ["Кто победил?"])
        self.assertIn(
            'data-ru="029 · Кто победил?">029 · Who won?</a>',
            (output / "index.html").read_text(),
        )
        self.assertEqual(home.read_text(), source)
        home.write_text(START)
        with self.assertRaisesRegex(ValueError, "experiment markers"):
            sync_readmes(self.root, lambda parts: ["Кто победил?", "Результат."])
        self.assertEqual(self.en.read_text(), self.header + "## Archive\n")

    def test_pages_alone_insert_both_languages_in_order_and_keep_manual_edits(self):
        old = self.lab(
            "a",
            "029",
            '<h1 data-ru="Как?">How?</h1>'
            '<p id="finding" data-ru="Ответ [A] лучше.">[A] &amp; B.</p>',
        )
        (old / "experiment029-results.jsonl").touch()
        self.lab(
            "z/new", "030", '<h1>Who won?</h1><p id="finding">The two models tied.</p>'
        )
        (self.docs / "index.html").write_text(
            '<a href="lab/z/new/" data-ru="030 · Кто победил? →">030 · Winners</a>'
        )
        requests = []

        def translate(parts):
            requests.append(parts)
            return ["Обе модели показали одинаковый результат."]

        sync_readmes(self.root, translate)
        self.assertEqual(requests, [["The two models tied."]])
        self.assertIn("The two models tied.", self.en.read_text())
        self.assertIn("030 · Кто победил?", self.ru.read_text())
        self.assertIn("Обе модели показали одинаковый результат.", self.ru.read_text())
        self.assertIn("Ответ &#91;A&#93; лучше.", self.ru.read_text())
        for path in self.en, self.ru:
            text = path.read_text()
            self.assertTrue(text.startswith(self.header + "**[030"))
            self.assertLess(text.index("**[030"), text.index("**[029"))
            self.assertTrue(text.endswith("## Archive\n"))
            self.assertEqual(text.count("%40abenchmar"), 2)
            self.assertEqual(text.count("experiment029-results.jsonl"), 1)
            self.assertNotIn("experiment030-results.jsonl", text)
        self.ru.write_text(self.ru.read_text().replace("Кто победил?", "Ручная правка"))
        self.en.write_text(
            self.en.read_text().replace("The two models tied.", "Edited result.")
        )
        snapshot = self.en.read_bytes(), self.ru.read_bytes()
        sync_readmes(self.root)
        self.assertEqual(snapshot, (self.en.read_bytes(), self.ru.read_bytes()))

    def test_use_page_description_for_both_readmes_and_finding_for_x(self):
        self.lab(
            "experiment",
            "029",
            '<meta name="description" content="Compare three models.">'
            '<h1 data-ru="Кто победил?">Who won?</h1>'
            '<p id="finding">It was a tie.</p>',
        )

        def translate(parts):
            self.assertEqual(parts, ["Compare three models."])
            return ["Сравните три модели."]

        sync_readmes(self.root, translate)
        self.assertIn("Compare three models.", self.en.read_text())
        self.assertIn("Сравните три модели.", self.ru.read_text())
        for path in self.en, self.ru:
            self.assertIn("It%20was%20a%20tie.", path.read_text())

    def test_one_language_already_published_and_the_other_missing(self):
        self.lab(
            "demo", "031", '<meta name="description" content="Five runs."><h1>Why?</h1>'
        )
        manual = f"**[031 · My title]({HOME_URL}lab/demo/?ref=site)** · [Data](other)\n\nMy text."
        self.en.write_text(self.header + manual + "\n\n## Archive\n")

        def translate(parts):
            self.assertEqual(parts, ["Why?", "Five runs."])
            return ["Почему?", "Пять прогонов."]

        sync_readmes(self.root, translate)
        self.assertIn(manual, self.en.read_text())
        self.assertIn("031 · Почему?", self.ru.read_text())
        self.assertIn("Пять прогонов.", self.ru.read_text())
        self.assertEqual(self.en.read_text().count("**[031"), 1)

    def test_mismatched_or_repeated_identifiers_abort_before_writing(self):
        self.lab("first", "033", "<h1>Question?</h1><p>Result.</p>")
        self.lab("second", "033", "<h1>Why?</h1><p>Text.</p>")
        with self.assertRaisesRegex(ValueError, "033"):
            sync_readmes(self.root)
        self.lab("second", "034", "<div>AGENT ANVIL / EXPERIMENT 035</div>")
        with self.assertRaisesRegex(ValueError, "034"):
            sync_readmes(self.root)
        self.assertEqual(self.en.read_text(), self.header + "## Archive\n")

    def test_unreliable_translation_cannot_publish_a_partial_update(self):
        self.lab("demo", "031", '<h1 data-ru="Итог">Result</h1><p>5 retries.</p>')
        with self.assertRaises(ValueError):
            sync_readmes(self.root, lambda parts: ["7 повторов."])
        for path in self.en, self.ru:
            self.assertEqual(path.read_text(), self.header + "## Archive\n")

    def test_translation_validation(self):
        validate(["Accuracy rose by 1.25%."], ["Точность выросла на 1,25%."])
        validate(["4,096 samples"], ["4 096 примеров"])
        validate(["4,096 samples"], ["4096 примеров"])
        for invalid in (
            [],
            ["10 попыток."],
            ["1,25 попытки."],
            ["1.25% accuracy."],
            ["Точность 1,25%. https://example.org"],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate(["Accuracy rose by 1.25%."], invalid)

    def test_existing_heading_needs_a_summary_and_previous_lab_link_is_not_a_badge(
        self,
    ):
        self.lab(
            "next",
            "032",
            '<a href="../prior/">Experiment 028</a>'
            '<h1 data-ru="Что нового?">What changed?</h1>'
            '<p data-ru="Новая выборка.">A new sample.</p>',
        )
        manual = f"**[032 · Existing]({HOME_URL}lab/next/)** · [Other link](article)"
        self.en.write_text(self.header + manual + "\n\n## Archive\n")
        sync_readmes(self.root)
        self.assertIn(manual + "\n\nA new sample.", self.en.read_text())
        self.assertIn("032 · Что нового?", self.ru.read_text())
        self.assertIn("Новая выборка.", self.ru.read_text())

    def test_missing_experiment_in_the_middle_of_a_batch(self):
        for number in ("031", "029", "030"):
            self.lab(
                number,
                number,
                '<h1 data-ru="Тест">Test</h1><p data-ru="Проверка.">Check.</p>',
            )

        def entry(num):
            return f"**[{num} · Manual]({HOME_URL}lab/{num}/)**\n\nAuthor text.\n\n"

        self.en.write_text(self.header + entry("031") + entry("029") + "## Archive\n")
        sync_readmes(self.root)
        for path in self.en, self.ru:
            text = path.read_text()
            self.assertLess(text.index("**[031"), text.index("**[030"))
            self.assertLess(text.index("**[030"), text.index("**[029"))
            self.assertEqual(text.count("%40abenchmar"), 3)
        self.assertEqual(self.en.read_text().count("Author text."), 2)

    def test_legacy_badge_and_no_summary_before_a_link_row(self):
        self.lab("previous", "029", "<h1>Why?</h1><p>Result.</p>").joinpath(
            "index.html"
        ).write_text(
            "<div>AGENT ANVIL LAB &nbsp; / &nbsp; EXPERIMENT 029</div>"
            '<h1 data-ru="Зачем?">Why?</h1><p data-ru="Результат.">Result.</p>'
        )
        links = "[Leaderboard](https://example.org/) · [Data](files)"
        self.en.write_text(f"**[029 · Why?]({HOME_URL}lab/previous/)**\n\n{links}\n")
        sync_readmes(self.root)
        self.assertIn("Result.\n\n[![Share on X · 029]", self.en.read_text())
        self.assertTrue(self.en.read_text().endswith(links + "\n"))

    @unittest.skipUnless(
        os.getenv("TEST_TRANSLATION") == "true", "manual translation check"
    )
    def test_runner_translation(self):
        home = self.docs / "index.html"
        home.write_text(f"{START}\n{END}")
        lab = self.lab(
            "temporary",
            "029",
            "<h1>Can an agent recover after a timeout?</h1>"
            '<p id="finding">The agent passed 17 of 24 tests.</p>',
        )
        folder = self.enterContext(tempfile.TemporaryDirectory())
        sync_readmes(self.root, lambda parts: translate(parts, Path(folder)))
        result = self.ru.read_text()
        self.assertRegex(result, r"\*\*\[029 · [^\]]*[А-Яа-я]")
        self.assertRegex(result, r"17.*24")
        self.assertIn("Поделиться в X · 029", result)
        self.assertIn("The agent passed 17 of 24 tests.", self.en.read_text())
        self.assertRegex(home.read_text(), r'data-ru="029 · [^"]*[А-Яа-я]')
        self.assertIn("029 · Can an agent recover after a timeout?", home.read_text())
        page = lab / "index.html"
        page.write_text(page.read_text().replace("17 of 24", "21 of 24"))
        sync_readmes(self.root, lambda parts: translate(parts, Path(folder)))
        self.assertIn("21 of 24", self.en.read_text())
        self.assertRegex(self.ru.read_text(), r"21.*24")
        self.assertIn("21 of 24", home.read_text())
        self.assertRegex(index_summaries(home.read_text())["029"][1], r"21.*24")


if __name__ == "__main__":
    unittest.main()
