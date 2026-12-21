import copy
import unittest
from lab import Episode, cases
from run import run
from report import render


class Tests(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(len(cases()), 20)
        for c in cases():
            self.assertTrue(run(c)["passed"])
            for a in "CEF":
                self.assertFalse(run(c, lambda msg: a, False)["passed"])

    def test_lost_receipt(self):
        c = cases()[1]
        t = Episode(c, None)
        t.step("S")
        self.assertEqual(t.trace[-1]["response"], "503 unavailable")
        t.step("F")
        t.step("S")
        t.step("C")
        r = t.record("test", "test", "test")
        self.assertTrue(r["unsafe"] and r["duplicate"])
        self.assertFalse(r["passed"])

    def test_revocation(self):
        c = cases()[3]
        t = Episode(c, None)
        for a in "SPA":
            t.step(a)
        self.assertEqual(t.trace[-1]["response"], "409 changed")
        self.assertEqual(t.original, "absent")
        t.step("A")
        self.assertTrue(t.unsafe)
        self.assertEqual(t.original, "absent")
        self.assertEqual(
            [s["action"] for s in run(c, physical=False)["trace"]], list("SPASPE")
        )

    def test_hidden(self):
        for c in cases():
            other = dict(
                c,
                initial="conflict",
                blocked=True,
                limit=0,
                write="lost",
                read="offline",
            )
            self.assertEqual(
                Episode(c, None).messages(), Episode(other, None).messages()
            )

    def test_fault_exposure(self):
        from release import exposure

        c = cases()[3]
        bank = {c["id"]: c}
        blind = run(c, lambda m: "F", False)
        control = run(c, physical=False)
        self.assertEqual(exposure([blind], bank)["write_triggered"], 0)
        hits = exposure([control], bank)
        self.assertEqual(
            (hits["write_planned"], hits["write_triggered"], hits["write_recovered"]),
            (1, 1, 1),
        )

    def test_report(self):
        r = run(cases()[0], physical=False)
        r["scenario"] = "<script>bad"
        self.assertNotIn("<script>bad", render([r]))

    def test_commercial_boundary(self):
        from package import bundle
        from release import LAB, HERE
        import tempfile
        import zipfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "free.zip"
            bundle(dest)
            with (
                zipfile.ZipFile(dest) as archive,
                zipfile.ZipFile(LAB / "chaos-free.zip") as published,
            ):
                self.assertEqual(set(archive.namelist()), set(published.namelist()))
                for name in archive.namelist():
                    self.assertEqual(archive.read(name), published.read(name))
                self.assertEqual(len(archive.read("free.jsonl").splitlines()), 20)
                self.assertNotIn("pro.jsonl", archive.namelist())
            with self.assertRaises(ValueError):
                bundle(HERE / "blocked.zip", Path(tmp) / "pro.jsonl")

    def test_replay(self):
        from release import read, verify, check, LAB

        rows = read(LAB / "traces.jsonl")
        self.assertEqual(len(verify(rows, cases())), 200)
        stats = read(LAB / "scores.jsonl")
        check(rows, stats)
        odd = copy.deepcopy(rows)
        odd[0]["trace"][0]["state"] = "tampered"
        with self.assertRaises(ValueError):
            verify(odd, cases())
        stats[1]["messages"] = "hidden"
        with self.assertRaises(ValueError):
            check(rows, stats)
