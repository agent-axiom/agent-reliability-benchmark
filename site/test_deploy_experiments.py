"""Offline checks for deployment decisions and production verification."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import deploy_experiments as deploy
from build_assets import ASSET_MARKER, build
from experiment_index import render_index
from lab_pages import END, HOME_URL, START, lab_pages


class Deployment(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.docs = self.root / "docs"
        self.home = self.docs / "index.html"
        self.docs.mkdir()
        self.home.write_text(
            f"<!doctype html><html><head>{ASSET_MARKER}</head>{START}\n{END}</html>"
        )
        self.lab("lab/first", "001")
        self.lab("lab/archive/nested", "003")
        self.lab("lab/tools", None)
        self.home.write_text(
            render_index(self.home.read_text(), lab_pages(self.docs), {})
        )
        self.pages = deploy.numbered(self.docs)
        self.old = render_index(self.home.read_text(), {"001": self.pages["001"]}, {})
        self.open = self.enterContext(
            patch.object(deploy, "build_opener")
        ).return_value.open
        self.sleep = self.enterContext(patch.object(deploy.time, "sleep"))
        self.enterContext(patch.object(deploy, "ROOT", self.root))
        self.enterContext(redirect_stderr(io.StringIO()))

    def lab(self, directory, number):
        folder = self.docs / directory
        folder.mkdir(parents=True)
        badge = f"<div>Agent Anvil / Experiment {number}</div>" if number else ""
        (folder / "index.html").write_text(
            f'<html><body>{badge}<h1 data-ru="Кто &amp; как?">Who &amp; how?</h1></body></html>'
        )

    def command(self, command):
        with (
            patch.object(sys, "argv", ["deploy_experiments.py", command]),
            redirect_stdout(io.StringIO()) as out,
        ):
            deploy.main()
        return out.getvalue()

    def response(self, body, url=HOME_URL, content_type="text/html"):
        result = io.BytesIO(body)
        result.status = 200
        result.geturl = lambda: url
        result.headers = Message()
        result.headers["Content-Type"] = content_type
        return result

    def built_home(self):
        output = self.root / "output"
        build(self.docs, output)
        return (output / "index.html").read_bytes()

    def plan_against(self, published):
        self.open.side_effect = [self.response(published)]
        return self.command("plan")

    def test_plan_additions_and_repeat_after_deployment(self):
        self.open.side_effect = [
            TimeoutError(),
            self.response(self.old.encode()),
            self.response(self.built_home()),
        ]
        self.assertEqual(self.command("plan"), "deploy=true\n")
        self.sleep.assert_called_once()
        self.assertEqual(self.command("plan"), "deploy=false\n")
        changed = self.home.read_text().replace("Who &amp; how?", "An earlier title")
        self.assertEqual(deploy.missing(self.pages, changed), set())
        self.assertEqual(deploy.missing(self.pages, self.old), {"003"})
        self.assertEqual(set(self.pages), {"001", "003"})

    def test_bootstrap_and_homepage_edits_with_the_same_experiments(self):
        published = self.built_home()
        old = self.home.read_bytes().replace(ASSET_MARKER.encode(), b"")
        self.assertEqual(self.plan_against(old), "deploy=true\n")
        self.home.write_text(
            self.home.read_text().replace("</head>", "<title>New</title></head>")
        )
        self.assertEqual(self.plan_against(published), "deploy=true\n")
        published = self.built_home()
        self.home.write_text(self.home.read_text().replace("Кто", "Когда"))
        self.assertEqual(self.plan_against(published), "deploy=true\n")
        self.assertEqual(self.plan_against(self.built_home()), "deploy=false\n")

    def test_existing_lab_pages_generated_buttons_and_static_assets(self):
        for name in (
            "lab/first/index.html",
            "lab/archive/nested/index.html",
            "lab/archive/nested/data/rows.jsonl",
            "lab/first/metrics.csv",
            "lab/shared.js",
            "style.css",
            "app.js",
            "assets/figure.svg",
        ):
            with self.subTest(name=name):
                path = self.docs / name
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists():
                    path.write_bytes(b"first")
                published = self.built_home()
                path.write_bytes(path.read_bytes() + b"\n")
                self.assertEqual(self.plan_against(published), "deploy=true\n")
        published = self.built_home()
        with patch("build_assets.LAB_LOCALE", "<!-- new locale script -->"):
            self.assertEqual(self.plan_against(published), "deploy=true\n")

    def test_asset_add_move_and_delete(self):
        original = self.built_home()
        data = self.docs / "lab/first/results.csv"
        data.write_text("results")
        self.assertEqual(self.plan_against(original), "deploy=true\n")
        published = self.built_home()
        data = data.rename(data.with_name("renamed.csv"))
        self.assertEqual(self.plan_against(published), "deploy=true\n")
        published = self.built_home()
        data.unlink()
        self.assertEqual(self.plan_against(published), "deploy=true\n")
        self.assertEqual(self.plan_against(original), "deploy=false\n")

    def test_unrelated_files_and_cloudflare_beacon_do_not_redeploy(self):
        published = self.built_home()
        (self.root / "README.md").write_text("New docs")
        (self.docs / "lab/tools/index.html").write_text("<main>Updated tool</main>")
        (self.docs / "lab/tools/data.csv").write_text("New data")
        (self.docs / "lab/first/index.html").touch()
        self.assertEqual(self.plan_against(published), "deploy=false\n")
        beacon = b'<script src="https://static.cloudflareinsights.com/beacon.min.js"></script>'
        injected = published.replace(b"</html>", beacon + b"</html>")
        self.assertEqual(self.plan_against(injected), "deploy=false\n")

    def test_missing_or_duplicated_marker_stops_planning(self):
        source = self.home.read_text()
        for replacement in ("", ASSET_MARKER * 2):
            self.home.write_text(source.replace(ASSET_MARKER, replacement))
            with self.assertRaisesRegex(ValueError, "benchmark-assets"):
                self.command("plan")
        self.open.assert_not_called()

    def test_only_cloudflare_analytics_can_differ_from_the_built_page(self):
        body = b"<body>028\n  </body>"
        beacon = b'<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js/v123" crossorigin="anonymous"></script>\n'
        self.open.side_effect = [
            self.response(body.replace(b"</body>", script + b"</body>"))
            for script in (beacon.replace(b"cloudflareinsights", b"other"), beacon)
        ]
        deploy.live(HOME_URL, body)
        self.sleep.assert_called_once()

    def test_incomplete_index_and_rollback_are_refused(self):
        home = self.home.read_text()
        for bad in (
            home.replace(END, ""),
            START + home,
            home.replace("</html>", ""),
            home.replace("003 ·", "004 ·"),
            home.replace("003 ·", "001 ·"),
            home.replace('href="lab/', 'href="https://other.example/'),
            home.replace("lab/first/", "lab/changed/"),
            home.replace("Кто", "Who").replace("как", "how"),
            home.replace("Previous experiments (1)", "Previous experiments (2)"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                deploy.missing(self.pages, bad)
        self.home.write_text(self.old)
        with self.assertRaises(ValueError):
            deploy.numbered(self.docs)

    def test_live_legacy_and_new_summaries_are_validated_independently(self):
        legacy = self.home.read_text()
        summaries = {
            "001": ("First & last.", "Первый & последний."),
            "003": ("Old.", "Было."),
        }
        published = render_index(legacy, self.pages, {}, summaries=summaries)
        self.assertEqual(deploy.missing(self.pages, legacy), set())
        self.assertEqual(deploy.missing(self.pages, published), set())
        new = published.replace("Old.", "New.").replace("Было.", "Стало.")
        self.home.write_text(new)
        self.assertEqual(self.plan_against(published.encode()), "deploy=true\n")
        self.assertEqual(self.plan_against(self.built_home()), "deploy=false\n")
        for bad in (
            published.replace('data-experiment="001"', 'data-experiment="003"'),
            published.replace("Было.", "English only."),
            published.replace("Old.", "<script>Old.</script>"),
            published.replace('href="lab/first/"', 'href="lab/another/"'),
        ):
            with self.assertRaises(ValueError):
                self.plan_against(bad.encode())

    def test_redirect_invalid_content_and_outage_give_no_decision(self):
        self.assertIsNone(deploy.NoRedirect().redirect_request(None))
        self.open.side_effect = [
            self.response(self.old.encode(), url=HOME_URL + "other/"),
            self.response(self.old.encode(), content_type="text/plain"),
            HTTPError(HOME_URL, 302, "Redirect", {}, None),
        ]
        for problem in (ValueError, ValueError, HTTPError):
            with self.assertRaises(problem):
                self.command("plan")
        self.sleep.assert_not_called()
        self.open.side_effect = TimeoutError()
        with self.assertRaises(RuntimeError):
            self.command("plan")

    def test_verify_retries_stale_cdn_and_checks_nested_and_older_pages(self):
        public = self.root / "output"
        build(self.docs, public)
        nested = "lab/archive/nested/"
        self.open.side_effect = [
            self.response(self.old.encode()),
            self.response((public / "index.html").read_bytes()),
            HTTPError(HOME_URL + nested, 404, "Not yet visible", {}, None),
            self.response(
                (public / nested / "index.html").read_bytes(), HOME_URL + nested
            ),
            self.response(
                (public / "lab/first/index.html").read_bytes(), HOME_URL + "lab/first/"
            ),
        ]
        self.assertEqual(self.command("verify"), "")
        self.assertEqual(self.sleep.call_count, 2)
        self.assertEqual(
            [c.args[0].full_url for c in self.open.call_args_list],
            [
                HOME_URL,
                HOME_URL,
                HOME_URL + nested,
                HOME_URL + nested,
                HOME_URL + "lab/first/",
            ],
        )
        self.open.side_effect = lambda req, timeout: self.response(
            (public / "index.html").read_bytes(), req.full_url
        )
        with self.assertRaisesRegex(RuntimeError, "archive/nested/"):
            self.command("verify")


if __name__ == "__main__":
    unittest.main()
