import json
import sqlite3
from contextlib import closing
import unittest
from design import CLOUD, jobs, payload
from cloud.protocol import reserve, protocol_id, sha
from audit import audit
from replay import normalize
from design import record


class LedgerAudit(unittest.TestCase):
    def test_request_and_reservation_binding(self):
        tests = [c for m in CLOUD for c in jobs(m)]
        raw = [
            record(c, '{"action":"accept"}', False, 211, 10, c["revision"])
            for c in tests
        ]
        rows = [normalize(c, r) for c, r in zip(tests, raw, strict=True)]
        pin = protocol_id()
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute(
                "create table charges(pin,model,task,step,payload,amount,phase,data)"
            )

            def add(c, amount=None, response=None):
                request = payload(c)
                db.execute(
                    "insert into charges values(?,?,?,?,?,?,?,?)",
                    (
                        pin,
                        c["model"],
                        c["id"],
                        0,
                        sha(request),
                        amount or reserve(c["model"], request),
                        "done" if response else "unknown",
                        json.dumps(response) if response else None,
                    ),
                )

            for c, r, item in zip(tests, raw, rows, strict=True):
                add(c, item["api_units"], r)
            add(c)
            self.assertEqual(audit(db, rows)["unconfirmed"], 1)
            for change in (
                "update charges set amount=1 where phase='unknown'",
                "update charges set payload='bad' where rowid=1",
                "delete from charges where rowid=5",
                "update charges set phase='pending' where rowid=1",
            ):
                db.execute("savepoint test")
                db.execute(change)
                with self.assertRaises(AssertionError):
                    audit(db, rows)
                db.execute("rollback to test")
