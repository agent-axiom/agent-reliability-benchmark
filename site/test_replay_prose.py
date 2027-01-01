"""Check schema resolution and full consumption of prose definitions."""

import unittest

from replay_measure import measure, select_rows
from replay_prose import prose_measure


class ProseMeasureTests(unittest.TestCase):
    def test_filters_and_grouping_in_both_languages(self):
        fields = {"model", "success", "response_time"}
        for text in (
            "We report the median response time for successful requests by model.",
            "Медиана `response_time` для успешных запросов по моделям.",
            "The median of response_time where success per model",
            "Median response time where success, grouped by model",
        ):
            with self.subTest(text=text):
                result = prose_measure(text, fields)
                self.assertEqual(
                    result,
                    {
                        "expression": "median(response_time)",
                        "where": "success",
                        "group_by": ["model"],
                    },
                )
                rows = [
                    {"success": True, "response_time": 15},
                    {"success": False, "response_time": 0},
                ]
                self.assertEqual(
                    measure(select_rows(rows, result["where"]), result["expression"]),
                    15,
                )

    def test_nested_and_non_identifier_fields(self):
        fields = {"timing.elapsed_ms", "request-id", "model", "arm"}
        self.assertEqual(
            prose_measure(
                "95th percentile of timing.elapsed_ms by model and arm", fields
            ),
            {
                "expression": 'quantile(field("timing.elapsed_ms"), 0.95)',
                "group_by": ["model", "arm"],
            },
        )
        self.assertEqual(
            prose_measure("Число уникальных request-id", fields),
            {"expression": 'distinct(field("request-id"))'},
        )
        self.assertEqual(
            prose_measure("99-й перцентиль timing.elapsed_ms", fields),
            {"expression": 'quantile(field("timing.elapsed_ms"), 0.99)'},
        )

    def test_rate_and_percentage_keep_denominator(self):
        rows = [
            {"status": "ok", "latency_ms": 500, "valid": True},
            {"status": "ok", "latency_ms": 501, "valid": True},
            {"status": "err", "latency_ms": 300, "valid": False},
            {"status": "err", "latency_ms": 100, "valid": False},
        ]
        for text, expected in (
            ('Percentage of trials where status is "ok" and latency_ms <= 500', 25),
            ("Share of requests with status = ok and latency_ms is at most 500", 0.25),
            ('Доля попыток, где status равен "ok" и latency_ms не более 500', 0.25),
            ("Процент ответов с latency_ms ниже 500", 50),
            ("Процент ответов с latency_ms ниже 500 мс", 50),
            ("Rate of trials with latency_ms under 500ms", 0.5),
            ("Number of cases with valid", 2),
            ("Rate of trials with not valid", 0.5),
            ("Fraction of trials where latency_ms<501 among valid", 0.5),
        ):
            with self.subTest(text=text):
                result = prose_measure(text, set(rows[0]))
                selected = (
                    select_rows(rows, result["where"]) if "where" in result else rows
                )
                self.assertEqual(measure(selected, result["expression"]), expected)

    def test_flag_aliases_and_operator_substrings(self):
        fields = {"is_success", "passed", "discovered", "distance", "coverage"}
        self.assertEqual(
            prose_measure("Success rate", fields), {"expression": "rate(is_success)"}
        )
        self.assertEqual(
            prose_measure("Pass rate where discovered", fields),
            {"expression": "rate(passed)", "where": "discovered"},
        )
        self.assertEqual(
            prose_measure(
                "Share of trials with is_success and distance over 5 and coverage >= 0.9",
                fields,
            ),
            {"expression": "rate(is_success and distance > 5 and coverage >= 0.9)"},
        )
        self.assertIsNone(prose_measure("Pass rate", fields | {"is_pass"}))
        self.assertIsNone(prose_measure("Success rate", fields | {"success"}))
        self.assertIsNone(
            prose_measure("Percentage of trials with latency_ms < 1 s", {"latency_ms"})
        )

    def test_new_combinations_use_the_observed_columns(self):
        self.assertEqual(
            prose_measure(
                "Weighted mean of quality by sample_weight by model",
                {"quality", "sample_weight", "model"},
            ),
            {
                "expression": "weighted_mean(quality, sample_weight)",
                "group_by": ["model"],
            },
        )
        rows = [
            {"pred": 1, "truth": 4, "n": 1},
            {"pred": 9, "truth": 5, "n": 3},
        ]
        for text, expected in (
            ("Mean absolute error between pred and truth", 3.5),
            ("RMSE of pred vs truth", (25 / 2) ** 0.5),
            ("Средневзвешенное значение pred с весами n", 7),
            ("Average of pred weighted by n", 7),
            ("Ratio of total pred to total truth", 10 / 9),
            ("Sum of n divided by sum of truth", 4 / 9),
            ("Число уникальных pred где n >= 2", 1),
            ("Share of trials where pred > truth", 0.5),
        ):
            with self.subTest(text=text):
                result = prose_measure(text, set(rows[0]))
                selected = (
                    select_rows(rows, result["where"]) if "where" in result else rows
                )
                self.assertAlmostEqual(
                    measure(selected, result["expression"]), expected
                )

    def test_unknown_or_ambiguous_evidence(self):
        fields = {
            "score",
            "total_score",
            "total-score",
            "success",
            "succeeded",
            "model",
            "valid",
        }
        for text in (
            "Mean total score",
            "Median score for successful runs",
            "Average score excluding warmups",
            "Average score by missing",
            "Average score by model and model",
            "Mean score when valid by model (trim 10%)",
            "Share of rows where success and valid or succeeded",
            "Rate of cases with score below 3 except failures",
            "Fraction of cases where valid and nonexistent",
            "Percentage of trials where score <= 500 ms",
            "Mean score.__class__",
            "Average score; print('x')",
            "Mean of __import__('os')",
            "95 score",
        ):
            with self.subTest(text=text):
                self.assertIsNone(prose_measure(text, fields))
        self.assertEqual(
            prose_measure("mean total_score", fields),
            {"expression": "mean(total_score)"},
        )


if __name__ == "__main__":
    unittest.main()
