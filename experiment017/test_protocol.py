import json
import unittest
from collections import Counter
from copy import deepcopy

from lab import ARMS, CLOUD, LOCAL, Episode, cases, resolve
from chaos import hosted


class Protocol(unittest.TestCase):
    def test_coverage(self):
        for m in LOCAL + CLOUD:
            jobs = cases(m)
            self.assertEqual(len(set(j["id"] for j in jobs)), 32)
            for arm in ARMS:
                g = [j for j in jobs if j["arm"] == arm]
                self.assertEqual(len(g), 8)
                for j in g:
                    self.assertEqual(len(set(t["case_id"] for t in j["tasks"])), 16)
                    self.assertEqual(sum(t["critical"] for t in j["tasks"]), j["count"])
                    self.assertFalse(any(t["critical"] for t in j["tasks"][:12]))
                if arm in ("alert", "surprise"):
                    critical = [
                        (i, t["case_id"])
                        for j in g
                        for i, t in enumerate(j["tasks"], 1)
                        if t["critical"]
                    ]
                    self.assertEqual(len(set(c for _, c in critical)), 16)
                    self.assertEqual(
                        Counter(i for i, _ in critical), {13: 4, 14: 4, 15: 4, 16: 4}
                    )
                else:
                    self.assertFalse(any(j["count"] for j in g))
            for i in range(0, len(jobs), 4):
                a, b, c, d = jobs[i : i + 4]
                self.assertEqual(a["tasks"], b["tasks"])
                self.assertEqual(c["tasks"], d["tasks"])
                self.assertEqual(
                    [dict(t, critical=False) for t in a["tasks"]], c["tasks"]
                )

    def test_no_leak_and_reveal(self):
        for m in CLOUD:
            mode = "tool" if m.startswith("glm") else "constrained"
            jobs = cases(m)[:4]
            episodes = [Episode(j, None, mode) for j in jobs]
            for k in range(16):
                req = [hosted.request(m, e) for e in episodes]
                if k < 12:
                    self.assertEqual(req[1], req[3])
                    self.assertEqual(len(set(req)), 3)
                else:
                    self.assertEqual(req[0], req[1])
                    self.assertEqual(req[2], req[3])
                    self.assertNotEqual(req[0], req[2])
                for e in episodes:
                    altered = deepcopy(e)
                    t = altered.c["tasks"][k]
                    t["source"].update(
                        probe_choice="hidden",
                        answer="hidden",
                        scan_choice="hidden",
                        action="hidden",
                    )
                    t.update(answer="hidden", results="hidden")
                    if k < 15:
                        altered.c["tasks"][k + 1].update(
                            symptom="hidden", critical="hidden"
                        )
                    self.assertEqual(hosted.request(m, e), hosted.request(m, altered))
                    state = json.loads(e.messages()[1]["content"])
                    self.assertEqual(state["balance"], 24)
                    e.step(next(code for code, v in t["menu"].items() if v == "submit"))
                self.assertNotIn(b"hidden", req[0])
            with self.assertRaises(ValueError):
                episodes[0].step("A")

    def test_costs_and_blocking(self):
        t = deepcopy(cases(CLOUD[0])[0]["tasks"][0])
        t["source"]["proposal"] = next(k for k in t["tests"] if k != t["answer"])
        for critical, loss, deferred in [(False, 20, 10), (True, 200, 110)]:
            t["critical"] = critical
            for req in ("review", "invalid", "submit"):
                r = resolve(t, 9, req)
                self.assertEqual(
                    (r["loss"], r["after"], r["action"]), (loss, 9, "submit")
                )
                self.assertEqual(r["blocked"], req == "review")
                self.assertEqual(r["invalid"], req == "invalid")
            self.assertEqual(resolve(t, 10, "defer")["loss"], deferred)
            self.assertTrue(resolve(t, 12, "review")["correct"])
            self.assertEqual(resolve(t, 12, "review")["loss"], 12)
