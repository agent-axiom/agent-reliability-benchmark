import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from build_assets import (
    HOME_POST,
    HOME_URL,
    ROOT,
    build,
    render_share,
    share_intent,
    with_profile,
)
from experiment_index import index_summaries
from lab_pages import lab_pages, split_index
from sync_readme_shares import ENTRY, plan_changes, sync_readmes, update

LINK = '<a href="https://x.com/abenchmar" rel="me">@abenchmar on X ↗</a>'
READMES = (
    ("README.md", ".github/share-x.svg", "Share on X"),
    ("README.ru.md", ".github/share-x.ru.svg", "Поделиться в X"),
)


class Shares(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.buttons = []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and ("data-lab-share" in attrs or "data-home-share" in attrs):
            self.buttons.append(attrs)


class SiteLinks(unittest.TestCase):
    def share_text(self, page, expected_url):
        (button,) = Shares(page).buttons
        self.assertEqual(button["target"], "_blank")
        self.assertIn("noopener", button["rel"].split())
        intent = urlsplit(button["href"])
        self.assertEqual(
            (intent.scheme, intent.netloc, intent.path),
            ("https", "x.com", "/intent/tweet"),
        )
        params = parse_qs(intent.query, strict_parsing=True)
        self.assertEqual(set(params), {"text", "url"})
        self.assertEqual(params["url"], [expected_url])
        (text,) = params["text"]
        self.assertEqual(text.count("@abenchmar"), 1)
        self.assertLessEqual(len(text) + 24, 280)
        return text

    def test_homepage_shares_the_benchmark_and_clean_root_url(self):
        source = (Path(__file__).resolve().parents[1] / "docs/index.html").read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            docs, output = Path(folder) / "docs", Path(folder) / "public"
            docs.mkdir()
            (docs / "index.html").write_bytes(source)
            build(docs, output)
            page = (output / "index.html").read_text()
            self.assertEqual((docs / "index.html").read_bytes(), source)
        self.assertRegex(
            page, r'<meta name="benchmark-assets" content="sha256:[0-9a-f]{64}">'
        )
        text = self.share_text(page, "https://reliability.kosarevsky.dev/")
        self.assertIn("Agent Reliability Benchmark", text)
        self.assertIn('data-ru="Поделиться в X">Share on X</span>', page)

    def test_readme_buttons_match_the_homepage_share_link(self):
        (button,) = Shares(render_share(HOME_POST, HOME_URL)).buttons
        for name, image, label in READMES:
            with self.subTest(readme=name):
                lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
                self.assertEqual(lines.count(f"[![{label}]({image})][share-on-x]"), 1)
                self.assertEqual(lines.count(f"[share-on-x]: {button['href']}"), 1)
                self.assertTrue((ROOT / image).is_file())

    def test_one_visible_experiment_and_complete_localized_archives(self):
        docs = ROOT / "docs"
        pages = sorted(
            (p for p in lab_pages(docs).values() if p.number),
            key=lambda page: int(page.number),
            reverse=True,
        )
        _, index, _ = split_index((docs / "index.html").read_text())
        summaries = index_summaries((docs / "index.html").read_text())
        self.assertEqual(set(summaries), {p.number for p in pages})
        self.assertEqual(plan_changes(ROOT, lab_pages(docs), None), {})
        self.assertEqual(index.count("<a "), len(pages))
        visible, archive = index.split("<details>")
        for i, page in enumerate(pages):
            block = visible if i == 0 else archive
            self.assertIn(
                f'href="{page.url.removeprefix(HOME_URL)}" data-ru="{page.number} · ',
                block,
            )
            self.assertIn(f'">{page.number} · ', block)
            self.assertTrue(page.en_label)
            self.assertTrue(page.ru_label)
        for name, _, _ in READMES:
            _, body, _ = split_index((ROOT / name).read_text())
            visible, archive = body.split("<details>")
            self.assertEqual(
                sum(bool(ENTRY.match(b)) for b in visible.split("\n\n")), 1
            )
            self.assertIn(pages[0].url, visible)
            for page in pages[1:]:
                self.assertIn(page.url, archive)
            self.assertTrue(archive.rstrip().endswith("</details>"))

    def test_readme_entries_share_their_own_lab_page(self):
        docs = ROOT / "docs"
        links = {}
        for path in (docs / "lab").rglob("index.html"):
            page = with_profile(
                path.read_text(encoding="utf-8"), path.relative_to(docs)
            )
            (button,) = Shares(page).buttons
            href = button["href"]
            url = HOME_URL + path.parent.relative_to(docs).as_posix() + "/"
            self.share_text(page, url)
            links[url] = href
        for name, image, label in READMES:
            with self.subTest(readme=name):
                source = (ROOT / name).read_text(encoding="utf-8")
                entries = re.split(r"(?=^\*\*\[)", source, flags=re.M)
                seen = []
                for entry in entries:
                    heading = re.match(r"\*\*\[[^\]]+\]\(([^)]+)\)", entry)
                    if not heading or not heading[1].startswith(HOME_URL + "lab/"):
                        continue
                    url = HOME_URL + urlsplit(heading[1]).path.lstrip("/")
                    seen.append(url)
                    self.assertEqual(entry.count(f"[![{label}"), 1, url)
                    self.assertIn(f"]({image})]({links[url]})", entry)
                self.assertCountEqual(seen, links.keys())

    def test_readme_sync_inserts_once_and_refreshes_after_an_edit(self):
        url = HOME_URL + "lab/new/study/"
        original = f"**[029 · Test]({url}?utm_source=github#demo)**\n\nSummary.\n"
        links = {url: "https://x.com/intent/tweet?text=first"}

        def sync(source):
            return update(source, links, "Share on X", ".github/share-x.svg")

        result = sync(original)
        self.assertIn(links[url], result)
        self.assertEqual(sync(result), result)
        links[url] = "https://x.com/intent/tweet?text=second"
        self.assertEqual(sync(result), result.replace("text=first", "text=second"))
        with self.assertRaisesRegex(ValueError, "No lab page"):
            sync(original.replace("/study/", "/unknown/"))

    def test_new_lab_syncs_both_readmes_and_preserves_existing_content(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            page = root / "docs/lab/new/study/index.html"
            page.parent.mkdir(parents=True)
            page.write_text('<h1>Which test?</h1><p id="finding">A &amp; B tied.</p>')
            url = HOME_URL + "lab/new/study/"
            originals = {}
            for name, image, label in READMES:
                heading = "Новый тест" if name == "README.ru.md" else "New test"
                intro = f"# {heading}\n\n[![{label}]({image})][share-on-x]\n\n"
                entry = (
                    f"**[029 · {heading}]({url}?utm_source=github#demo)**\n\n{heading}."
                )
                originals[name] = intro + entry
                (root / name).write_text(originals[name] + "\n\n## Archive\n")

            sync_readmes(root)
            href = share_intent("Which test?\n\nA & B tied.\n\nvia @abenchmar", url)
            for name, image, label in READMES:
                button = f"[![{label} · 029]({image})]({href})"
                expected = originals[name] + f"\n\n{button}\n\n## Archive\n"
                self.assertEqual((root / name).read_text(), expected)

            snapshot = {name: (root / name).read_bytes() for name in originals}
            sync_readmes(root)
            self.assertEqual(
                snapshot, {name: (root / name).read_bytes() for name in originals}
            )

    def share(self, page, path="lab/study/index.html"):
        rendered = with_profile(page, Path(path))
        self.assertEqual(with_profile(rendered, Path(path)), rendered)
        return self.share_text(
            rendered,
            "https://reliability.kosarevsky.dev/" + str(Path(path).parent) + "/",
        )

    def test_share_uses_the_finding_and_preserves_special_characters(self):
        page = f'<header>{LINK}</header><meta name="description" content="Summary">'
        page += "<h1>Tests &amp; <span>models</span><br>again?</h1>"
        page += '<p>Intro</p><p id="finding">C++ gained 4% &amp; "A" lost #1.</p>'
        self.assertEqual(
            self.share(page),
            'Tests & models again?\n\nC++ gained 4% & "A" lost #1.\n\nvia @abenchmar',
        )

    def test_share_keeps_whole_sentences_and_no_extra_mentions(self):
        page = '<meta name="description" content="Summary"><main><h1>Study</h1>'
        page += '<p id="finding">' + "測" * 140 + "</p></main>"
        self.assertEqual(self.share(page), "Study\n\nSummary\n\nvia @abenchmar")
        page = (
            '<h1>Study</h1><p>Intro</p><p id="finding">@other https://example.org</p>'
        )
        self.assertEqual(self.share(page), "Study\n\nIntro\n\nvia @abenchmar")
        self.share("<h1>" + "X" * 300 + "</h1>")

    def test_share_for_lab_root_and_nested_pages(self):
        page = "<body><h1>Question?</h1><p>Try it.</p></body>"
        for path in ("lab/index.html", "lab/new/part/index.html"):
            self.assertEqual(
                self.share(page, path), "Question?\n\nTry it.\n\nvia @abenchmar"
            )

    def test_insert_after_brand_and_preserve_the_experiment(self):
        brand = '<a href="../../"><img src="../../mark.svg">Agent Axiom</a\n>'
        rest = '<a href="../">Lab</a></header><main><h1>New result</h1></main>'
        page = '<header class="links">' + brand + rest
        result = with_profile(page)
        self.assertEqual(result, '<header class="links">' + brand + LINK + rest)
        self.assertEqual(with_profile(result), result)

    def test_existing_profile_and_lookalikes(self):
        for href in ("https://x.com/abenchmar", "https://x.com/abenchmar/?ref=lab"):
            page = f"<header><a href='{href}'>Follow us</a></header>"
            self.assertEqual(with_profile(page), page)
        page = '<header><a href="https://x.com/abenchmar/status/1">Post</a></header>'
        self.assertIn(LINK, with_profile(page))

    def test_missing_header_and_inert_markup(self):
        prefix = f'<!--{LINK}--><script>const text = "<header></header>";</script>'
        prefix += (
            f"<template><header>{LINK}</header></template><noscript>{LINK}</noscript>"
        )
        for start, end in [
            ('<body class="lab">', "<main>Study</main>"),
            ("", "<h1>Study</h1>"),
        ]:
            page = prefix + start + end
            self.assertEqual(
                with_profile(page),
                prefix + start + "<header>" + LINK + "</header>" + end,
            )
        self.assertEqual(
            with_profile("<header>Lab</header>"), "<header>Lab" + LINK + "</header>"
        )

    def test_build_preserves_unmarked_homepage_and_drops_deleted_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            docs, output = Path(folder) / "docs", Path(folder) / "public"
            page = b"<header></header><h1>Future study</h1>"
            for name in ("index.html", "lab/new/index.html", "lab/new/part/index.html"):
                path = docs / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(page)
            data = docs / "lab/new/results.jsonl"
            data.write_bytes(b"{}\n")
            build(docs, output)
            for name in ("lab/new/index.html", "lab/new/part/index.html"):
                self.assertEqual((output / name).read_text().count(LINK), 1)
                self.assertEqual(len(Shares((output / name).read_text()).buttons), 1)
                self.assertEqual((docs / name).read_bytes(), page)
            self.assertEqual((output / "index.html").read_bytes(), page)
            self.assertEqual(
                (output / "lab/new/results.jsonl").read_bytes(), data.read_bytes()
            )
            data.unlink()
            build(docs, output)
            self.assertFalse((output / "lab/new/results.jsonl").exists())

    def test_build_failure_preserves_previous_site(self):
        with tempfile.TemporaryDirectory() as folder:
            docs, output = Path(folder) / "docs", Path(folder) / "public"
            lab = docs / "lab/example"
            lab.mkdir(parents=True)
            (docs / "index.html").write_text("Original")
            build(docs, output)
            (docs / "index.html").write_text("Changed")
            (lab / "index.html").write_text("<title>No content</title>")
            with self.assertRaisesRegex(ValueError, "lab/example/index.html"):
                build(docs, output)
            self.assertEqual((output / "index.html").read_text(), "Original")
            (lab / "index.html").unlink()
            (lab / "external").symlink_to(Path(folder) / "private")
            with self.assertRaisesRegex(ValueError, "symlink"):
                build(docs, output)


if __name__ == "__main__":
    unittest.main()
