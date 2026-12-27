import json
import unittest
from collections import Counter
from copy import deepcopy
from lab import BUDGETS, CLOUD, LOCAL, Episode, cases, resolve
from chaos import hosted


class Design(unittest.TestCase):
    def test_pairing(self):
        jobs = cases(LOCAL[0])
        self.assertEqual(len({j["id"] for j in jobs}), 32)
        for b in BUDGETS:
            g = [j for j in jobs if j["budget"] == b]
            for i in range(4):
                x, y = [j for j in g if j["rotation"] == i]
                self.assertEqual(x["tasks"], y["tasks"][::-1])
                self.assertEqual(len(set(t["case_id"] for t in x["tasks"])), 16)
                counts = Counter(
                    t["case_id"] for j in g for t in j["tasks"][i * 4 : i * 4 + 4]
                )
                self.assertEqual(set(counts.values()), {2})
            self.assertEqual(
                [j["tasks"] for j in g], [j["tasks"] for j in jobs if j["budget"] == 8]
            )

    def test_request_blindness(self):
        for m in CLOUD:
            mode = "tool" if m.startswith("glm") else "constrained"
            j = cases(m)[0]
            other = deepcopy(j)
            other["tasks"][0]["source"].update(
                answer="secret",
                probe_choice="secret",
                scan_choice="secret",
                action="secret",
            )
            other["tasks"][0]["answer"] = "secret"
            other["tasks"][1]["symptom"] = "secret"
            a, b = Episode(j, None, mode), Episode(other, None, mode)
            self.assertEqual(hosted.request(m, a), hosted.request(m, b))
            self.assertEqual(hosted.parse(mode, '{"action":"E"}', False), "E")
            self.assertNotIn(b"secret", hosted.request(m, b))
            self.assertEqual(
                json.loads(a.messages()[1]["content"])["proposal"],
                j["tasks"][0]["source"]["proposal"],
            )

    def test_cap_feedback_and_fallback(self):
        j = deepcopy(cases(CLOUD[0])[0])
        t = j["tasks"][0]
        t["source"]["scan_choice"] = next(k for k in t["tests"] if k != t["answer"])
        e = Episode(j)
        for n, task in enumerate(j["tasks"]):
            data = json.loads(e.messages()[1]["content"])
            self.assertEqual(data["tasks_left_including_this"], 16 - n)
            if n == 1:
                self.assertEqual(data["balance"], 0)
                self.assertEqual(data["past_errors"], 1)
                self.assertEqual(data["previous"]["outcome"], "wrong")
            e.step(next(k for k, v in task["menu"].items() if v == "scan"))
            self.assertEqual(e.balance, 0)
            self.assertEqual(e.trace[-1]["blocked"], n > 0)
        self.assertEqual(e.trace[0]["loss"], 48)
        self.assertTrue(e.done)
        with self.assertRaises(ValueError):
            e.step("A")
        for a in ["invalid", "review", "defer"]:
            r = resolve(t, 8, a)
            self.assertEqual(
                (r["action"], r["after"], r["final"]),
                ("submit", 8, t["source"]["proposal"]),
            )
            self.assertEqual(r["invalid"], a == "invalid")
        self.assertTrue(resolve(t, 12, "review")["correct"])
        self.assertEqual(resolve(t, 10, "defer")["loss"], 10)
