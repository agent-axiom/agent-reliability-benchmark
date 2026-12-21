"""Additional measurement after the main protocol was frozen."""

from names import renamed
from tasks import HERE, MODELS, sha
from report import read, OUT, PAIRED
from pathlib import Path
import csv
import sys
import json


def main(folder=None):
    dest = HERE / "name-only.json"
    rows = read(OUT / "experiment006.jsonl")
    checks = {} if folder else json.loads(dest.read_text())
    results = []
    for m in MODELS:
        pairs = []
        for row in rows:
            if row["model"] != m:
                continue
            code = renamed(row["source"])
            if not code:
                continue
            k = m + "/" + row["id"]
            if folder:
                checks[k] = json.loads(
                    (
                        folder / "name-only" / "checks" / m / (row["id"] + ".json")
                    ).read_text()
                )
            info = checks[k]
            assert sha(code) == info["digest"] and info["screen"] == "ready"
            p = info["pairs"]
            assert (
                1 <= len(p) <= 5
                and all(x == PAIRED for x in p[:-1])
                and (p[-1] != PAIRED or len(p) == 5)
            )
            pairs.append(p)
        results.append(
            dict(
                model=m,
                renamed=len(pairs),
                fixed_pass=sum(p[0][0] == "pass" for p in pairs),
                both_pass=sum(p[0] == ["pass", "pass"] for p in pairs),
                stable=sum(p == [PAIRED] * 5 for p in pairs),
            )
        )
    assert sum(r["renamed"] for r in results) == len(checks)
    dest.write_text(json.dumps(checks, sort_keys=True, indent=2) + "\n")
    with (OUT / "name-only.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(results)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
