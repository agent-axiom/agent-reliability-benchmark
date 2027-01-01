"""Exercise the boundary between authored descriptions, data and computed copy."""

import tempfile
import unittest
from pathlib import Path

from replay_description import described_metrics
from replay_sources import description_snapshot
from translate_ru import validate


class DescriptionTests(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = base / "docs/lab/samples"
        self.folder.mkdir(parents=True)
        self.experiment = base / "experiment101"
        self.experiment.mkdir()
        self.page = self.folder / "index.html"
        self.page.write_text("<h1>Sample experiment</h1>")
        self.protocol = self.experiment / "PROTOCOL.md"
        self.readme = self.experiment / "README.md"
        self.rows = [
            {"model": "A", "latency_ms": 10, "status": "ok", "tokens": 5},
            {"model": "B", "latency_ms": 50, "status": "ok", "tokens": 15},
            {"model": "A", "latency_ms": 90, "status": "err", "tokens": 10},
        ]

    def snapshot(self):
        return description_snapshot(self.folder, self.experiment)

    def result(self, rows=None):
        return described_metrics(
            self.rows if rows is None else rows, self.snapshot()[0]
        )

    def test_multiple_sources_and_equivalent_plans(self):
        self.page.write_text(
            '<meta name="description" content="We measure the 95th percentile of latency_ms by model.">'
        )
        self.protocol.write_text(
            "# Protocol\n\n**Primary metric:** \x60p95(latency_ms) by model\x60.\n"
            '- Secondary metric: efficiency = sum(tokens) / sum(latency_ms) where status == "ok".\n'
        )
        self.readme.write_text("## Дополнительная метрика\n\nМедиана tokens.\n")
        result = self.result()
        self.assertEqual(result["sources"], ["PROTOCOL.md", "index.html"])
        self.assertAlmostEqual(result["total"]["value"], 86)
        self.assertEqual([g["value"] for g in result["groups"]], [86, 50])
        self.assertEqual(
            [m["total"]["value"] for m in result["secondary"]], [1 / 3, 10]
        )
        self.assertEqual(result["secondary"][0]["total"]["included"], 2)
        self.assertIn("p95", result["finding"]["en"])

    def test_narrative_inert_markup_and_already_generated_findings_are_ignored(self):
        empty = self.snapshot()
        self.page.write_text(
            "<!-- Metric: mean(tokens) -->"
            "<script>Metric: mean(tokens)</script><style>Metric: mean(tokens)</style>"
            "<template><p>Metric: mean(tokens)</p></template>"
            "<div hidden><span>Metric: mean(tokens)</span></div>"
            '<p id="finding" data-ru="Метрика: сумма tokens.">Metric: mean(tokens).</p>'
            "<p>We report results here. This experiment measures how agents handle delays.</p>"
        )
        self.protocol.write_text(
            "<!-- Metric: sum(tokens). -->\n> Metric: mean(tokens).\n"
            "    Metric: mean(tokens).\n\n~~~text\nMetric: mean(tokens).\n~~~\n"
        )
        self.assertEqual(self.snapshot(), empty)
        self.page.write_text("<p>We measure the average <code>tokens</code>.</p>")
        self.assertNotEqual(self.snapshot(), empty)
        self.assertEqual(self.result()["total"]["value"], 10)

    def test_comparisons_and_grouped_percentages_are_plain_and_bilingual(self):
        self.page.write_text(
            '<p>We measure the percentage of trials where status is "ok" and '
            "latency_ms &lt; 50 by model.</p>"
        )
        report = self.result()
        self.assertAlmostEqual(report["total"]["value"], 100 / 3)
        self.assertEqual([g["value"] for g in report["groups"]], [50, 0])
        en, ru = report["finding"]["en"], report["finding"]["ru"]
        validate([en], [ru])
        self.assertIn("below 50", en)
        self.assertIn("меньше 50", ru)
        self.assertIn("33.333333%", ru)
        self.assertNotRegex(en + ru, r"[<>\n]")

    def test_compound_measure_does_not_claim_a_single_rate_or_percentile(self):
        for expr in ("rate(x) - rate(y)", "p95(a) / p95(b)"):
            self.protocol.write_text("Metric: " + expr)
            result = self.result([{"x": True, "y": False, "a": 8, "b": 4}])
            self.assertIn(result["calculation"]["expression"], result["finding"]["en"])

    def test_incomplete_conditions_ambiguous_fields_and_implicit_joins_fail(self):
        for body in (
            "mean(tokens). Exclude failed trials.",
            "share of trials where tokens < 1,000",
            "mean(\x60request-id\x60)",
            'rate(status == "two  words")',
            "mean(tokens) except outliers",
            "share of trials where status is ok",
            'mean(field("a.x") - field("b.x"))',
            "sum(tokens) by model",
            "mean of a.x",
            "sum(tokens) by unknown",
        ):
            with self.subTest(body=body):
                self.protocol.write_text("Primary metric: " + body)
                rows = [
                    dict(row, a=[{"x": 1}], b=[{"x": 2}], ok="ok", request=12, id=7)
                    for row in self.rows
                ]
                rows[0]["model"] = 1
                if body == "mean of a.x":
                    rows[0]["a"] = []
                with self.assertRaises(ValueError):
                    self.result(rows)

    def test_multiple_primary_metrics_or_untrusted_paths_are_rejected(self):
        self.readme.write_text("Metric: mean(tokens).")
        self.page.write_text("<p>Primary outcome: median tokens.</p>")
        with self.assertRaisesRegex(ValueError, "unambiguous"):
            self.result()
        self.protocol.symlink_to(self.readme)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.snapshot()


if __name__ == "__main__":
    unittest.main()
