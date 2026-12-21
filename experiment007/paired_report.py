"""Offline replay. The model outputs are data, never executable inputs."""

import csv
import json
import sys
from pathlib import Path
from study import ARMS, BASE, BANK, LOCAL, CLOUD, ROOT, sha, prompt
from report import classify, PAIRED
from cloud.protocol import RATES, USD

HERE = Path(__file__).resolve().parent
OUT = ROOT / "docs/lab/repair"
DATA = OUT / "experiment007.jsonl"
MODELS = CLOUD + LOCAL


def read(f):
    return list(map(json.loads, f.read_text().splitlines()))


def collect(folder, repo, old):
    reviews = json.loads((HERE / "reviews.json").read_text())
    rows = []
    for m in MODELS:
        for a in ARMS:
            label = m + "-" + a
            for i, r in enumerate(read(folder / "runs" / (label + ".jsonl"))):
                c = BANK[i]
                assert r["id"] == c["id"] and r["arm"] == a and r["model"] == m
                assert sha(json.dumps(prompt(repo, old, m, i, a))) == r["prompt_sha256"]
                r.update(
                    json.loads(
                        (folder / "checks" / label / (r["id"] + ".json")).read_text()
                    )
                )
                key = label + "/" + r["id"]
                r.update(
                    reviews.pop(key)
                    if r["pairs"] == [PAIRED] * 5
                    else dict(accepted=False, note="")
                )
                r.update(outcome=classify(r), api_units=price(r))
                rows.append(r)
    assert not reviews
    return rows


def price(r):
    return (
        0
        if r["model"] in LOCAL
        else RATES[r["model"]].price(r["input_tokens"], r["output_tokens"])
    )


def paired(subset):
    hits = sum(r["accepted"] for r in subset)
    gains = sum(
        r["accepted"] and not BASE[r["model"], r["id"]]["accepted"] for r in subset
    )
    losses = sum(
        not r["accepted"] and BASE[r["model"], r["id"]]["accepted"] for r in subset
    )
    return dict(
        total=len(subset),
        hits=hits,
        gains=gains,
        losses=losses,
        distinct=len({r["id"] for r in subset if r["accepted"]}),
        units=sum(r.get("api_units", 0) for r in subset if "arm" in r),
    )


def score(rows):
    assert len(rows) == 960 and {(r["model"], r["id"], r["arm"]) for r in rows} == {
        (m, b, a) for m, b in BASE for a in ARMS
    }
    assert sum(r["api_units"] for r in rows) <= 5 * USD
    reviews = json.loads((HERE / "reviews.json").read_text())
    for r in rows:
        assert price(r) == r["api_units"] and classify(r) == r["outcome"]
        assert r["accepted"] == (r["outcome"] == "confirmed")
        if r["pairs"] == [PAIRED] * 5:
            assert (
                reviews.pop(r["model"] + "-" + r["arm"] + "/" + r["id"])
                == dict(note=r["note"], accepted=r["accepted"])
                and r["note"]
            )
    assert not reviews
    stats = []
    for a in ["one-shot"] + ARMS:
        group = (
            list(BASE.values())
            if a == "one-shot"
            else [r for r in rows if r["arm"] == a]
        )
        print(a, paired(group))
        for m in MODELS:
            stats.append(
                dict(model=m, arm=a, **paired([r for r in group if r["model"] == m]))
            )
    return stats


if __name__ == "__main__":
    rows = collect(*map(Path, sys.argv[1:])) if len(sys.argv) > 1 else read(DATA)
    stats = score(rows)
    DATA.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    with (OUT / "experiment007-scores.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=stats[0], lineterminator="\n")
        w.writeheader()
        w.writerows(stats)
    view = [dict(id=c["id"], symptom=c["symptom"], pr=c["pr"]) for c in BANK]
    (OUT / "cases.json").write_text(json.dumps(view, indent=2) + "\n")
