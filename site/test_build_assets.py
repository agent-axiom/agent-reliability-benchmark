import tempfile
import unittest
from pathlib import Path

from build_assets import build, with_profile


LINK = '<a href="https://x.com/abenchmar" rel="me">@abenchmar on X ↗</a>'


class LabLinks(unittest.TestCase):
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

    def test_build_only_transforms_lab_pages_and_drops_deleted_assets(self):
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
