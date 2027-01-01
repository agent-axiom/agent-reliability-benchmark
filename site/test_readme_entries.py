"""Regression tests for publishing a lab page without editing either README."""

import os
import tempfile
import unittest
from pathlib import Path

from build_assets import HOME_URL, build
from lab_pages import START, END
from sync_readme_shares import sync_readmes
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
        self.lab(
            "temporary",
            "029",
            "<h1>Can an agent recover after a timeout?</h1>"
            '<p id="finding">The agent passed 17 of 24 tests.</p>',
        )
        with tempfile.TemporaryDirectory() as folder:
            sync_readmes(self.root, lambda parts: translate(parts, Path(folder)))
        result = self.ru.read_text()
        self.assertRegex(result, r"\*\*\[029 · [^\]]*[А-Яа-я]")
        self.assertRegex(result, r"17.*24")
        self.assertIn("Поделиться в X · 029", result)
        self.assertIn("The agent passed 17 of 24 tests.", self.en.read_text())
        self.assertRegex(home.read_text(), r'data-ru="029 · [^"]*[А-Яа-я]')
        self.assertIn("029 · Can an agent recover after a timeout?", home.read_text())


if __name__ == "__main__":
    unittest.main()
