"""Frozen local-only construction of matched suites for four held-out candidates."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment022.design import (  # noqa: E402,F401
    CLOUD,
    LOCAL,
    MODELS,
    LETTERS,
    REVISIONS,
    messages,
    payload,
    record,
    RATES,
    URLS,
    USD,
    sha,
    cases as previous,
)
from experiment022.sources import OLD, REPOS  # noqa: E402

OUT = ROOT / "docs/lab/curation"
ARMS = ("r0", "r1", "r2", "r3")
PILOT = ARMS[:2]
N = 4096
SIZES = (8, 16, 20, 32, 48, 64, 96)
POLICIES = ("random", "hard", "split", "stable", "easy")


def cases():
    path = OUT / "experiment024-cases.jsonl"
    assert (
        sha(path.read_bytes())
        == "a5be7a65547b9278d88c6ef2314735eef59210715020762b1fec27d9635bbd30"
    )
    items = list(map(json.loads, path.read_text().splitlines()))
    old = previous()
    assert (
        len(items)
        == len({c["test"] for c in items})
        == len({c["fix"] for c in items})
        == len({(c["repo"], c["pr"]) for c in items})
        == 128
    )
    assert not {c["test"] for c in items} & {c["test"] for c in old}
    for i, c in enumerate(items):
        assert (
            c["id"] == f"C{i + 1:03}"
            and c["repo"] == REPOS[i // 32]
            and c["block"] == i // 4 + 1
        )
        assert all(
            c["fix"] != p["fix"]
            and (c["repo"], c["pr"]) != (p.get("repo", REPOS[0]), p["pr"])
            for p in old + OLD
        )
        assert not any(c["test"] in x for p in OLD for x in p["tests"])
        group = items[i // 4 * 4 : i // 4 * 4 + 4]
        assert sorted(c["choices"]) == sorted(g["test"] for g in group)
        assert sorted(g["choices"].index(g["test"]) for g in group) == list(range(4))
    return items


def jobs(model):
    arms = PILOT if model in LOCAL else ARMS
    for i, c in enumerate(cases()):
        k = i % len(arms)
        for arm in arms[k:] + arms[:k]:
            offset = ARMS.index(arm)
            tests = c["choices"][offset:] + c["choices"][:offset]
            yield dict(
                model=model,
                revision=REVISIONS[model],
                id=c["id"] + "-" + arm,
                arm=arm,
                case_id=c["id"],
                symptom=c["symptom"],
                framework=c["repo"],
                tests=tests,
                answer=LETTERS[tests.index(c["test"])],
                cap=384 if model in CLOUD else 1,
            )


def profile(rows):
    # Recompute local correctness directly from letters. Reject cloud or duplicate cells.
    idx = {}
    for r in rows:
        key = r["model"], r["id"]
        assert (
            key not in idx
            and r["model"] in LOCAL
            and r["status"] == "candidate"
            and r["output"] in tuple(LETTERS)
        )
        idx[key] = r["output"]
    assert len(idx) == 1536
    hits = {
        (m, c["case_id"], c["arm"]): idx[m, c["id"]] == c["answer"]
        for m in LOCAL
        for c in jobs(m)
    }
    result = []
    for c in cases():
        key = c["id"]
        counts = [sum(hits[m, key, a] for m in LOCAL) for a in PILOT]
        result.append(
            dict(
                case_id=key,
                errors=12 - sum(counts),
                disagreement=sum(k * (6 - k) for k in counts),
                double_misses=sum(
                    not any(hits[m, key, a] for a in PILOT) for m in LOCAL
                ),
            )
        )
    return result


def partition(seed):
    def key(x):
        return sha(f"024:{seed}:{x}".encode())

    pools = []
    hold = []
    for j in range(0, 32, 8):
        blocks = sorted(range(j + 1, j + 9), key=key)
        group = [i for b in blocks for i in range(b * 4 - 4, b * 4)]
        hold.extend(group[-8:])
        pools.append(sorted(group[:-8], key=lambda i: key(f"C{i + 1:03}")))
    return pools, hold


def suite(pools, profiles, policy):
    field = {
        "random": None,
        "hard": "errors",
        "split": "disagreement",
        "stable": "double_misses",
        "easy": "errors",
    }[policy]
    ranked = [
        sorted(group, key=lambda i: profiles[i][field], reverse=policy != "easy")
        if field
        else group
        for group in pools
    ]
    return [i for quartet in zip(*ranked) for i in quartet]
