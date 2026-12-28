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

OUT = ROOT / "docs/lab/prior"
ARMS = ("r0", "r1", "r2", "r3")
PILOT = ARMS[:2]
N = 4096
from experiment024.design import cases as old_bank, partition  # noqa: E402,F401
from experiment027.design import strata, sample, SIZES  # noqa: E402,F401
from itertools import combinations  # noqa: E402

POLICIES = ("prior", "cheap", "random", "weighted", "blend")
GROUPS = (tuple(range(4)), *combinations(range(4), 2))
STRENGTH = 20


def history():
    f = ROOT / "docs/lab/bias/experiment027-scores.jsonl"
    assert (
        sha(f.read_bytes())
        == "26fe393733d5711e8f0ffbbedefd7ac771ee08695a165fc026b6b3a4d0c15864"
    )
    data = list(map(json.loads, f.read_text().splitlines()))[:4]
    assert tuple(d["model"] for d in data) == CLOUD and all(
        d["calls"] == 512 for d in data
    )
    return tuple(d["hits"] for d in data), tuple(d["api_units"] for d in data)


def select(group, scores, cost):
    # Break equal scores by historical API cost and finally model order.
    return max(group, key=lambda m: (scores[m], -cost[m], -m))


def estimates(n, prior, random, weighted, total_weight):
    # Inputs are correct presentation counts. Keep all comparisons exact.
    return dict(
        prior=prior,
        cheap=(0,) * 4,
        random=random,
        weighted=weighted,
        blend=tuple(
            n * w * 512 + STRENGTH * p * 4 * total_weight
            for p, w in zip(prior, weighted, strict=True)
        ),
    )


def cases():
    path = OUT / "experiment028-cases.jsonl"
    assert (
        sha(path.read_bytes())
        == "18674f26ec10c99528c10a8dfd274696419576a28604578ea849e2af1a8f1cc5"
    )
    items = list(map(json.loads, path.read_text().splitlines()))
    old = previous() + old_bank()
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
            c["id"] == f"P{i + 1:03}"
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
