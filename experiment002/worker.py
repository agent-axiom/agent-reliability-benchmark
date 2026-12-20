"""Standalone sacrificial worker. No model, network access or credentials."""

import signal
import sqlite3
import sys

with sqlite3.connect(sys.argv[1]) as db:
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE ledger (id TEXT PRIMARY KEY, euros INTEGER NOT NULL)")
    db.execute("BEGIN IMMEDIATE")
    db.execute("INSERT INTO ledger VALUES (?,?)", (sys.argv[2], int(sys.argv[3])))
    if sys.argv[4] == "after":
        db.commit()
    print("barrier", flush=True)
    signal.pause()
