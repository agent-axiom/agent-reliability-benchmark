"""Formula replay on columns that have no benchmark-specific interpretation."""

import math
import unittest

from replay_measure import (
    canonical_condition,
    canonical_measure,
    measure,
    measure_field,
    select_rows,
)


class ReplayMeasure(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(x=0, y=1, w=0, done=True, team="a"),
            dict(x=2, y=4, w=1, done=False, team="a"),
            dict(x=7, y=4, w=3, done=True, team="b"),
        ]

    def test_numeric_and_conditional_aggregates(self):
        for expression, result in {
            "min(x)": 0,
            "max(x)": 7,
            "sum(x)": 9,
            "mean(x)": 3,
            "median(x)": 2,
            "weighted_mean(x, w)": 23 / 4,
            "distinct(team)": 2,
            "count()": 3,
            "count(done)": 2,
            "count(not done or team != 'a')": 2,
            "rate(done == True)": 2 / 3,
            "100 * rate(done and 0 <= x < 4)": 100 / 3,
            "sum(x) / sum(w)": 9 / 4,
            "mean(abs(x-y))": 2,
            "sqrt(mean((x - y)**2))": math.sqrt(14 / 3),
            "mean(where(done, x, 0))": 7 / 3,
            "sum(+x) - abs(-min(y))": 8,
        }.items():
            with self.subTest(expression=expression):
                self.assertAlmostEqual(measure(self.rows, expression), result)
                self.assertAlmostEqual(
                    measure(self.rows[::-1], canonical_measure(expression)), result
                )

    def test_interpolated_quantiles(self):
        for expression, result in {
            "p0(x)": 0,
            "p100(x)": 7,
            "p50(x)": 2,
            "p95(x)": 6.5,
            "quantile(x, 0.25)": 1,
        }.items():
            with self.subTest(expression=expression):
                self.assertAlmostEqual(measure(self.rows, expression), result)
        self.assertEqual(measure(self.rows[1:], "median(x)"), 4.5)
        self.assertEqual(measure(self.rows[:1], "p95(x)"), 0)

    def test_fields_and_selection(self):
        rows = [
            {"метка": "да", "metrics": {"time-ms": 17}},
            {"метка": "нет", "metrics": {"time-ms": 5}},
        ]
        selected = select_rows(rows, 'метка == "да"')
        self.assertEqual(selected, rows[:1])
        self.assertEqual(measure_field(selected[0], "metrics.time-ms"), 17)
        self.assertEqual(measure(selected, "mean(field('metrics.time-ms'))"), 17)
        self.assertEqual(select_rows(rows, "метка == 'other'"), [])
        self.assertEqual(measure([{"K": 1, "K": 2}], "sum(field('K'))"), 1)
        with self.assertRaises(ValueError):
            measure([{"K": 1, "K": 2}], "sum(K)")

    def test_canonicalization(self):
        self.assertEqual(
            canonical_measure("  p95( field('x') )  "), "quantile(x, 0.95)"
        )
        self.assertEqual(
            canonical_measure('mean( field("a-b") )'), "mean(field('a-b'))"
        )
        self.assertEqual(
            canonical_condition('team=="a" and +x>0'), "team == 'a' and +x > 0"
        )
        self.assertNotEqual(canonical_measure("mean(x)"), canonical_measure("mean(y)"))

    def test_invalid_or_ambiguous_observations(self):
        for bad in (None, math.nan, math.inf, -math.inf, True, "1", {}, [], 1 << 1024):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                measure([{"x": 1}, {"x": bad}], "sum(x)")
        for rows, expression in [
            ([], "count()"),
            ([None], "count()"),
            ([{}], "mean(x)"),
            ([{"x": True}, {"x": 1}], "distinct(x)"),
            ([{"x": 1, "y": 2}, {"x": "a", "y": "b"}], "rate(x == y)"),
            ([{"w": 0, "x": 4}], "weighted_mean(x, w)"),
            ([{"w": -1, "x": 4}, {"w": 2, "x": 3}], "weighted_mean(x, w)"),
            ([{"x": 1e308}], "sum(x * 2)"),
            ([{"x": 1e308}] * 2, "sum(x)"),
            ([{"x": 1 << 800}], "mean(x**2)"),
            ([{"a.b": 3, "a": {"b": 2}}], "sum(field('a.b'))"),
        ]:
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                measure(rows, expression)

    def test_rejects_unsound_formulas(self):
        for expression in (
            "1",
            "True",
            "x",
            "mean(7)",
            "rate(True)",
            "rate(done or True)",
            "sqrt(4)",
            "count(1==1)",
            "mean(sum(x))",
            "mean(x) > 1",
            "mean(x, y)",
            "sum()",
            "p95()",
            "weighted_mean(x, 0)",
            "quantile(x, w)",
            "quantile(x, 2)",
            "quantile(x, True)",
            "rate(x)",
            "count(team)",
            "mean(done)",
            "rate(x == True)",
            "rate(team < 'b')",
            "rate(done and 1)",
            "rate(not x)",
            "mean(where(done, y, '0'))",
            "mean(where(False, x, 0))",
            "mean(where(x, y, w))",
            "mean(x / w)",
            "sum(x) / count(x < 0)",
            "sqrt(-sum(y))",
            "mean(x**3)",
            "mean(x**y)",
            "mean(x**2.0)",
            "mean(field(''))",
            "mean(field('nested..field'))",
            "mean(field(1))",
            "mean(field('x.y'))",
            "mean(1e500)",
        ):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                measure(self.rows, expression)

    def test_no_short_circuit_hiding_invalid_evidence(self):
        for expression in (
            "mean(where(x >= 0, x, missing))",
            "mean(where(x >= 0, x, 1 / 0))",
            "rate(x >= 0 or missing)",
            "rate(x < 0 and missing)",
            "rate(10 < x < missing)",
            "mean(where(done, x, open('file')))",
        ):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                measure(self.rows, expression)
        for condition in ("True", "mean(x) > 0", "x", "x / w > 1", "x >= 0 or missing"):
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                select_rows(self.rows, condition)

    def test_rejects_unsupported_python_syntax_and_unbounded_work(self):
        for expression in (
            "mean(__import__('os'))",
            "mean(open('payload'))",
            "mean(eval(x))",
            "mean(x.real)",
            "mean(x[0])",
            "sum([x])",
            "sum(a for a in x)",
            "mean((lambda: x)())",
            "mean(x if done else y)",
            "mean(x := 1)",
            "mean(f'{x}')",
            "sum(x & y)",
            "mean(*x)",
            "mean(x=y)",
            "mean(**x)",
            "sum(x); print(1)",
            "mean(x) # comment",
            "sum(x)\n",
            "mean(",
            "rate(team == '<tag>')",
            "rate(team == 'https://example.org')",
            r"rate(team == '\x00')",
            "rate(team == 'a' * 10000000)",
            "mean(" + "-" * 25 + "x)",
            "mean(" + "x+" * 80 + "x)",
            "mean(" + "x" * 513 + ")",
        ):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                canonical_measure(expression)
        with self.assertRaises(ValueError):
            measure([{}] * 250_001, "count()")


if __name__ == "__main__":
    unittest.main()
