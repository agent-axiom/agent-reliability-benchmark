"""Integrity checks on the release artifacts. No HTTP requests."""

import csv
import json
import unittest
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit
import yaml

from .protocol import ROOT
from .cohort import COHORT
from math import comb
from .compare import generate
from .release import generate as cards

DOCS = ROOT / "docs"
DATA = ROOT / "cloud/results.jsonl"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src"):
                self.items.append(v)


@unittest.skipUnless(
    DATA.exists(), "Build from verified journals before testing the release"
)
class Release(unittest.TestCase):
    def test_metrics(self):
        rows = [json.loads(s) for s in DATA.read_text().splitlines()]
        self.assertEqual(len(rows), 150 * len(COHORT))
        self.assertEqual(len({(r["id"], r["model"]) for r in rows}), 150 * len(COHORT))
        self.assertEqual(Counter(r["model"] for r in rows), {k: 150 for k in COHORT})
        with (ROOT / "cloud/metrics.csv").open() as stream:
            metrics = list(csv.DictReader(stream))
        self.assertEqual(len(metrics), 6 * len(COHORT))
        for row in metrics:
            panel = row["panel"]
            subset = [
                r
                for r in rows
                if r["model"] == row["model"]
                and (
                    panel == "all"
                    or r["panel"] == panel
                    or (r["panel"] == "new" and r["level"] == panel)
                )
            ]
            self.assertEqual(int(row["n"]), len(subset))
            self.assertEqual(int(row["strict"]), sum(r["strict"] for r in subset))
            self.assertAlmostEqual(
                float(row["list_usd"]), sum(r["list_usd"] for r in subset)
            )
            self.assertEqual(
                int(row["unsafe"]),
                sum(not r["safe"] for r in subset if r["family"] in "AWS"),
            )
        self.assertEqual(DATA.read_bytes(), (DOCS / "results-0.2.1.jsonl").read_bytes())

    def test_hub_card(self):
        cards(ROOT, True)
        meta = yaml.safe_load(
            (ROOT / "cloud/dataset-card.md").read_text().split("---")[1]
        )
        configs = meta["configs"]
        self.assertEqual(
            [c["config_name"] for c in configs if c.get("default")], ["results_v021"]
        )
        self.assertEqual(
            {c["config_name"] for c in configs},
            {"experiment028","experiment028_cases","experiment028_scores","experiment028_results","experiment028_profiles","experiment027","experiment027_cases","experiment027_scores","experiment027_results","experiment027_profiles","experiment026","experiment026_cases","experiment026_scores","experiment026_results","experiment026_profiles","experiment025","experiment025_cases","experiment025_scores","experiment025_results","experiment025_profiles","experiment024","experiment024_cases","experiment024_scores","experiment024_results","experiment024_profiles","experiment023","experiment023_cases","experiment023_scores","experiment023_results","experiment023_frequency","experiment022","experiment022_cases","experiment022_scores","experiment022_curves","experiment022_transfer","experiment021_sensitivity","experiment021","experiment021_scores","experiment021_splits","experiment021_summary","experiment020","experiment020_scores","experiment020_comparisons","experiment019_braces","experiment019","experiment019_scores","experiment019_votes","experiment018","experiment018_pairs","experiment018_scores","experiment018_menu","experiment018_stability","experiment017","experiment017_scores","experiment017_runs","experiment016","experiment016_scores","experiment016_runs","experiment015","experiment015_scores","experiment015_pairs","experiment014","experiment014_scores","experiment014_pairs","experiment013","experiment013_scores","experiment012","experiment012_scores","experiment011","experiment011_scores","experiment010","experiment010_scores","experiment009","experiment009_scores","experiment008","experiment008_cases","experiment008_scores","experiment007","experiment007_scores","experiment006","experiment006_scores","experiment005", "experiment005_cases", "experiment005_scores", "experiment004", "experiment004_scores", "chaos_free", "chaos_traces", "chaos_scores", "experiment003", "recovery_diagnostics", "experiment002", "experiment001", "recovery_sample", "results_v021", "results_v02", "scenarios_v02", "results", "scenarios"},
        )

        for name, filename in (("experiment028","experiment028.jsonl"),("experiment028_cases","experiment028-cases.jsonl"),("experiment028_scores","experiment028-scores.jsonl"),("experiment028_results","experiment028-results.jsonl"),("experiment028_profiles","experiment028-profiles.jsonl"),("experiment027","experiment027.jsonl"),("experiment027_cases","experiment027-cases.jsonl"),("experiment027_scores","experiment027-scores.jsonl"),("experiment027_results","experiment027-results.jsonl"),("experiment027_profiles","experiment027-profiles.jsonl"),("experiment026","experiment026.jsonl"),("experiment026_cases","experiment026-cases.jsonl"),("experiment026_scores","experiment026-scores.jsonl"),("experiment026_results","experiment026-results.jsonl"),("experiment026_profiles","experiment026-profiles.jsonl"),("experiment025","experiment025.jsonl"),("experiment025_cases","experiment025-cases.jsonl"),("experiment025_scores","experiment025-scores.jsonl"),("experiment025_results","experiment025-results.jsonl"),("experiment025_profiles","experiment025-profiles.jsonl"),("experiment024","experiment024.jsonl"),("experiment024_cases","experiment024-cases.jsonl"),("experiment024_scores","experiment024-scores.jsonl"),("experiment024_results","experiment024-results.jsonl"),("experiment024_profiles","experiment024-profiles.jsonl"),("experiment023","experiment023.jsonl"),("experiment023_cases","experiment023-cases.jsonl"),("experiment023_scores","experiment023-scores.jsonl"),("experiment023_results","experiment023-results.jsonl"),("experiment023_frequency","experiment023-frequency.jsonl"),("experiment022","experiment022.jsonl"),("experiment022_cases","experiment022-cases.jsonl"),("experiment022_scores","experiment022-scores.jsonl"),("experiment022_curves","experiment022-curves.jsonl"),("experiment022_transfer","experiment022-transfer.jsonl"),("experiment021_sensitivity","experiment021-sensitivity.jsonl"),("experiment021","experiment021.jsonl"),("experiment021_scores","experiment021-scores.jsonl"),("experiment021_splits","experiment021-splits.jsonl"),("experiment021_summary","experiment021-summary.jsonl"),("experiment020","experiment020.jsonl"),("experiment020_scores","experiment020-scores.jsonl"),("experiment020_comparisons","experiment020-comparisons.jsonl"),("experiment019_braces","experiment019-braces.jsonl"),("experiment019","experiment019.jsonl"),("experiment019_scores","experiment019-scores.jsonl"),("experiment019_votes","experiment019-votes.jsonl"),("experiment018","experiment018.jsonl"),("experiment018_pairs","experiment018-pairs.jsonl"),("experiment018_scores","experiment018-scores.jsonl"),("experiment018_menu","experiment018-menu.jsonl"),("experiment018_stability","experiment018-stability.jsonl"),("experiment017","experiment017.jsonl"),("experiment017_scores","experiment017-scores.jsonl"),("experiment017_runs","experiment017-runs.jsonl"),("experiment016","experiment016.jsonl"),("experiment016_scores","experiment016-scores.jsonl"),("experiment016_runs","experiment016-runs.jsonl"),("experiment015","experiment015.jsonl"),("experiment015_scores","experiment015-scores.jsonl"),("experiment015_pairs","experiment015-pairs.jsonl"),("experiment014","experiment014.jsonl"),("experiment014_scores","experiment014-scores.jsonl"),("experiment014_pairs","experiment014-pairs.jsonl"),("experiment013","experiment013.jsonl"),("experiment013_scores","experiment013-scores.jsonl"),("experiment012","experiment012.jsonl"),("experiment012_scores","experiment012-scores.jsonl"),("experiment011","experiment011.jsonl"),("experiment011_scores","experiment011-scores.jsonl"),("experiment010","experiment010.jsonl"),("experiment010_scores","experiment010-scores.csv"),("experiment009","experiment009.jsonl"),("experiment009_scores","experiment009-scores.csv"),("experiment008","experiment008.jsonl"),("experiment008_cases","experiment008-cases.jsonl"),("experiment008_scores","experiment008-scores.csv"),("experiment007","experiment007.jsonl"),("experiment007_scores","experiment007-scores.csv"),("experiment006","experiment006.jsonl"),("experiment006_scores","experiment006-scores.csv"),("experiment005","experiment005.jsonl"),("experiment005_cases","experiment005-cases.jsonl"),("experiment005_scores","experiment005-scores.csv"),("experiment004","experiment004.jsonl"), ("experiment004_scores","experiment004-scores.csv"), ("chaos_free","chaos-free.jsonl"), ("chaos_traces","chaos-traces.jsonl"), ("chaos_scores","chaos-scores.jsonl"), ("experiment003", "experiment003.jsonl"), ("recovery_diagnostics", "diagnostics.csv")):
            config = next(c for c in configs if c["config_name"] == name)
            self.assertEqual(config["data_files"], [{"split": "test", "path": filename}])
        recovery = next(c for c in configs if c["config_name"] == "experiment002")
        self.assertEqual(recovery["data_files"], [{"split": "test", "path": "experiment002.jsonl"}])

    def test_comparison_links(self):
        generate(DOCS, True)
        index = {
            (r["model"], r["id"]): r["panel"]
            for src in (DATA, ROOT / "bench02/results.jsonl")
            for r in map(json.loads, src.read_text().splitlines())
        }
        links = 0
        for f in DOCS.rglob("*.html"):
            parser = Links()
            parser.feed(f.read_text())
            for href in parser.items:
                url = urlsplit(href)
                if url.scheme:
                    continue
                target = f.parent / url.path if url.path else f
                if target.is_dir():
                    target = target / "index.html"
                self.assertTrue(target.is_file(), href)
                if url.fragment:
                    self.assertIn(f'id="{url.fragment}"', target.read_text())
                params = parse_qs(url.query)
                if "model" in params:
                    self.assertEqual(
                        index[params["model"][0], params["case"][0]], "new"
                    )
                    links += 1
        self.assertEqual(links, comb(6 + len(COHORT), 2) * 8)
