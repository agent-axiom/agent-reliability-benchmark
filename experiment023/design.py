"""Freeze pilot statistics and generate only unseen cyclic menu orders."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment022 import design as pilot  # noqa: E402
from experiment022.design import (  # noqa: E402, F401
    CLOUD,
    LOCAL,
    MODELS,
    LETTERS,
    messages,
    payload,
    record,
    RATES,
    URLS,
    USD,
    sha,
)

OUT = ROOT / "docs/lab/difficulty"
ARMS = ("plus2", "plus3")
POLICIES = ("random", "hard", "split", "local", "easy")
N = 4096
SIZES = (8, 16, 20, 32, 48, 64, 96)
MODES = {"primary": (0, 0), "repeat": (1, 1), "shift": (0, 1)}


def cases():
    path = pilot.OUT / "experiment022-cases.jsonl"
    assert (
        sha(path.read_bytes())
        == "abf0094a70e52bbc7784b9d408dba76481fc8cc10705f2ee98ea52dac1e5d308"
    )
    return pilot.cases()


def jobs(model):
    for i, c in enumerate(cases()):
        for arm in ARMS[:: 1 if i % 2 else -1]:
            offset = 2 + ARMS.index(arm)
            tests = c["choices"][offset:] + c["choices"][:offset]
            yield dict(
                model=model,
                revision=pilot.REVISIONS[model],
                id=c["id"] + "-" + arm,
                arm=arm,
                case_id=c["id"],
                symptom=c["symptom"],
                framework=c["repo"],
                tests=tests,
                answer=LETTERS[tests.index(c["test"])],
                cap=384 if model in CLOUD else 1,
            )


def bank():
    raw = (pilot.OUT / "experiment022.jsonl").read_bytes()
    assert (
        sha(raw) == "22264af5aed01d5b9dec707f425669d110c56cb58dd6f390b2a03da88f919b37"
    )
    hits = {
        (r["case_id"], r["model"], r["arm"]): int(r["correct"])
        for r in map(json.loads, raw.splitlines())
    }
    assert len(hits) == 2560
    rows = []
    for c in cases():
        counts = [sum(hits[c["id"], m, a] for m in CLOUD) for a in pilot.ARMS]
        misses = 12 - sum(hits[c["id"], m, a] for m in LOCAL for a in pilot.ARMS)
        rows.append(
            dict(
                c,
                errors=misses + 8 - sum(counts),
                local_errors=misses,
                cloud_disagreements=sum(k * (4 - k) for k in counts),
            )
        )
    return rows


def partition(seed, holdout=32):
    assert holdout in (16, 32)

    def key(x):
        return sha(f"023:{seed}:{x}".encode())

    pools = []
    test = []
    for j in range(0, 32, 8):
        blocks = sorted(range(j + 1, j + 9), key=key)
        group = [i for b in blocks for i in range(b * 4 - 4, b * 4)]
        test.extend(group[-holdout // 4 :])
        pools.append(sorted(group[: -holdout // 4], key=lambda i: key(f"D{i + 1:03}")))
    return pools, test


def order(pool, rows, policy):
    if policy == "random":
        return pool
    field = {
        "hard": "errors",
        "split": "cloud_disagreements",
        "local": "local_errors",
        "easy": "errors",
    }[policy]
    return sorted(pool, key=lambda i: rows[i][field], reverse=policy != "easy")


if __name__ == "__main__":
    (OUT / "experiment023-cases.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in bank())
    )
