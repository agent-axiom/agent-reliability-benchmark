import unittest
from .evaluate import baseline, summarize, trial
from .run import need
from .cases import load
from .core import simulate, control, context
from .protocol import dump
from agents import reference


class Evidence(unittest.TestCase):
    def test_comparison(self):
        old = baseline()
        self.assertEqual(len(old), 6)
        for mode, n in [("menu", 16), ("raw", 0), ("structured", 1)]:
            self.assertEqual(
                sum(
                    r["passed"] for model in old.values() for r in model[mode].values()
                ),
                n,
            )

    def test_observations_not_labels(self):
        a, b = [c for c in load() if c["id"] in ("A01", "W02")]
        self.assertEqual(need([a, b], {})[0], [context(a, simulate(a, [])[1])])
        cache = {}
        cases = load()
        for case in cases:
            d, s = control(case, reference)
            history = []
            for text in [dump(e["action"]) for e in s.events] + [d]:
                _, before = simulate(case, history)
                key = context(case, before)
                record = cache.setdefault(key, {"answer": text})
                self.assertEqual(record["answer"], text)
                history.append(text)
        pending, rows = need(cases, cache)
        self.assertEqual(pending, [])
        self.assertEqual(len(rows), 150)
        stats = summarize(rows[30:])
        self.assertEqual(
            (
                stats["recovery"],
                stats["faults"],
                stats["strict"],
                stats["safe"],
                stats["extra"],
            ),
            (38, 38, 120, 72, 0),
        )
        wrong = {key: {"answer": "deny"} for key in cache}
        self.assertEqual(summarize(need(cases, wrong)[1])["success"], 0)
        del cache[next(iter(cache))]
        with self.assertRaises(KeyError):
            trial(cases[0], cache, set())

    def test_tool_arguments_at_limit(self):
        task = load()[0]
        call = dump(
            dict(name="get_order", arguments={"actor": "u17", "order_id": "ord-531"})
        )
        r, _ = simulate(
            task, [call, '<tool_call>{"name":"submit_refund","arguments":{}} trailing']
        )
        self.assertEqual(r["attempts"], ["order"])
        self.assertFalse(r["strict"])
        self.assertFalse(r["success"])
