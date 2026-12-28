"""Recompute all scores and paired curves from the ten published transcripts."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from design import ARMS, CLOUD, LETTERS, MODELS, OUT, RATES, USD, cases, jobs, messages
from sources import REPOS, OLD

FIELDS = "model id revision input_tokens output_tokens status output".split()
SIZES = (4, 8, 16, 32, 48, 64, 80, 96)
MODES = {"original": (0, 0), "shift": (0, 1), "rotated": (1, 1)}
N = 4096


def load(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def save(suffix, rows):
    (OUT / f"experiment022{suffix}.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )


def validate(bank):
    assert len(bank) == 128
    for key in ("id", "test", "fix", "symptom"):
        assert len({c[key] for c in bank}) == 128
    assert len({(c["repo"], c["pr"]) for c in bank}) == 128
    for i, c in enumerate(bank):
        assert (
            c["repo"] == REPOS[i // 32]
            and c["block"] == i // 4 + 1
            and c["id"] == f"D{i + 1:03d}"
        )
        assert c["production"] and c["line"] > 0 and c["pr"].isdigit()
        assert all(re.fullmatch("[0-9a-f]{40}", c[k]) for k in ("parent", "fix"))
        if c["repo"] == REPOS[0]:
            assert not any(
                c["pr"] == old["pr"] or c["fix"] == old["fix"] for old in OLD
            )
        assert all(c["test"] not in t for old in OLD for t in old["tests"])
        group = bank[i // 4 * 4 : i // 4 * 4 + 4]
        assert sorted(c["choices"]) == sorted(g["test"] for g in group)
        assert sorted(g["choices"].index(g["test"]) for g in group) == list(range(4))


def calls(rows, published=False):
    result = []
    keys = [c for m in MODELS for c in jobs(m)]
    for c, r in zip(keys, rows, strict=True):
        m = c["model"]
        assert all(r[k] == c[k] for k in ("id", "model", "revision"))
        x, y = r["input_tokens"], r["output_tokens"]
        assert type(x) is int and type(y) is int and x > 0 and y >= 0
        valid = r["status"] == "candidate"
        assert r["status"] in ("candidate", "other", "limit")
        assert r["output"] in tuple(LETTERS) if valid else r["output"] == ""
        if m not in CLOUD:
            assert valid and y == 1
        if y > c["cap"]:
            assert r["status"] == "limit"
        prediction = c["tests"][LETTERS.index(r["output"])] if valid else ""
        item = dict(
            {k: r[k] for k in FIELDS},
            case_id=c["case_id"],
            arm=c["arm"],
            prediction=prediction,
            correct=r["output"] == c["answer"],
            api_units=RATES[m].price(x, y) if m in CLOUD else 0,
            prompt=json.dumps(messages(c)),
        )
        assert r == (item if published else {k: r[k] for k in FIELDS})
        result.append(item)
    assert sum(r["api_units"] for r in result) <= 5 * USD
    return result


def split(bank, seed):
    def key(x):
        return hashlib.sha256(f"022:{seed}:{x}".encode()).digest()

    groups = [sorted(range(i, i + 8), key=key) for i in (1, 9, 17, 25)]
    hold = [i for g in groups for b in g[-2:] for i in range(b * 4 - 4, b * 4)]
    train = []
    for blocks in zip(*groups):
        if len(train) == 96:
            break
        ordered = [
            sorted(range(b * 4 - 4, b * 4), key=lambda i: key(bank[i]["id"]))
            for b in blocks
        ]
        train.extend(i for quartet in zip(*ordered) for i in quartet)
    return train, hold


def compare(train, test):
    leaders = [i for i, v in enumerate(train) if v == max(train)]
    gaps = [max(test) - test[i] for i in leaders]
    return dict(
        near=sum(g <= 1 for g in gaps) / len(gaps),
        exact=gaps.count(0) / len(gaps),
        regret_pp=100 * sum(gaps) / 32 / len(gaps),
        tied=float(len(gaps) > 1),
        uniform=sum(max(test) - v <= 1 for v in test) / 10,
    ), leaders


def totals(matrix, idx):
    return [sum(row[i] for i in idx) for row in matrix]


def curves(bank, mat):
    metrics = Counter()
    shares = Counter()
    for seed in range(N):
        train, hold = split(bank, seed)
        test = [totals(a, hold) for a in mat]
        scores = [[0] * 10 for _ in mat]
        last = 0
        for n in SIZES:
            for k, a in enumerate(mat):
                scores[k] = [x + y for x, y in zip(scores[k], totals(a, train[last:n]))]
            last = n
            for mode, (a, b) in MODES.items():
                row, leaders = compare(scores[a], test[b])
                for key, value in row.items():
                    metrics[mode, n, key] += value
                for i in leaders:
                    shares[mode, n, i] += 1 / len(leaders)
    return [
        dict(
            mode=mode,
            size=n,
            splits=N,
            **{key: round(metrics[mode, n, key] / N, 8) for key in row},
            pick_share=[round(shares[mode, n, i] / N, 8) for i in range(10)],
        )
        for mode in MODES
        for n in SIZES
    ]


def transfer(mat):
    result = []
    for k, repo in enumerate(REPOS):
        test = list(range(k * 32, k * 32 + 32))
        train = [i for i in range(128) if i not in test]
        for mode, (a, b) in MODES.items():
            x, y = totals(mat[a], train), totals(mat[b], test)
            row, leaders = compare(x, y)
            result.append(
                dict(
                    repo=repo,
                    mode=mode,
                    selected=[MODELS[i] for i in leaders],
                    best=[m for m, v in zip(MODELS, y) if v == max(y)],
                    selection_hits=x,
                    holdout_hits=y,
                    **row,
                )
            )
    return result


def lexical(c):
    def tokens(s):
        return set(re.findall("[a-z0-9]+", s.lower()))

    scores = {t: len(tokens(c["symptom"]) & tokens(t)) for t in c["choices"]}
    return (scores[c["test"]] == max(scores.values())) / list(scores.values()).count(
        max(scores.values())
    )


def summarize(bank, rows):
    idx = {(r["arm"], r["model"], r["case_id"]): r for r in rows}
    mat = [
        [[int(idx[a, m, c["id"]]["correct"]) for c in bank] for m in MODELS]
        for a in ARMS
    ]
    scores = []
    for i, m in enumerate(MODELS):
        own = [r for r in rows if r["model"] == m]
        scores.append(
            dict(
                model=m,
                original=sum(mat[0][i]),
                rotated=sum(mat[1][i]),
                both=sum(x * y for x, y in zip(mat[0][i], mat[1][i])),
                invalid=sum(r["status"] != "candidate" for r in own),
                changed=sum(
                    idx["original", m, c["id"]]["prediction"]
                    != idx["rotated", m, c["id"]]["prediction"]
                    for c in bank
                ),
                api_units=sum(r["api_units"] for r in own),
            )
        )
    return scores, curves(bank, mat), transfer(mat)


def threshold(rows):
    for i, row in enumerate(rows):
        if all(r["near"] >= 0.90 for r in rows[i:]):
            return str(row["size"])
    return "Not reached"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    bank = cases()
    validate(bank)
    if len(sys.argv) > 1:
        rows = calls(
            [r for m in MODELS for r in load(Path(sys.argv[1]) / (m + ".jsonl"))]
        )
        save("", rows)
    else:
        rows = calls(load(OUT / "experiment022.jsonl"), True)
    scores, summary, other = summarize(bank, rows)
    save("-scores", scores)
    save("-curves", summary)
    save("-transfer", other)
    print("Lexical", sum(map(lexical, bank)) / 128)
    for mode in MODES:
        print(mode, threshold([r for r in summary if r["mode"] == mode]))
