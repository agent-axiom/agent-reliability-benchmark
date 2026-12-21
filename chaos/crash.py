"""Single-use isolated SQLite writer stopped at a transaction barrier."""

import signal
import sqlite3
import sys

db = sqlite3.connect(sys.argv[1])
db.execute("BEGIN IMMEDIATE")
db.execute(
    "INSERT INTO journal VALUES ('original',?)",
    ("done" if sys.argv[2] == "absent" else sys.argv[2],),
)
if sys.argv[2] != "absent":
    db.commit()
print("ready", flush=True)
signal.pause()
