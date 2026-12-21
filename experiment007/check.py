"""Evaluate generated tests using the frozen Experiment 006 Docker harness."""

from study import BANK, ARMS, LOCAL, CLOUD
from evaluate import evaluate
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import time
from pathlib import Path


def check(folder, file):
    rows = list(map(json.loads, file.read_text().splitlines()))
    with ThreadPoolExecutor(4) as pool:
        jobs = []
        for c, r in zip(BANK, rows, strict=True):
            assert (
                c["id"] == r["id"] and r["model"] in LOCAL + CLOUD and r["arm"] in ARMS
            )
            jobs.append(
                pool.submit(evaluate, folder, c, r["model"] + "-" + r["arm"], r)
            )
        for j in jobs:
            j.result()


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    done = set()
    while len(done) < 40:
        for file in sorted(set((folder / "runs").glob("*.jsonl")) - done):
            check(folder, file)
            done.add(file)
        if "--watch" not in sys.argv:
            break
        time.sleep(3)
