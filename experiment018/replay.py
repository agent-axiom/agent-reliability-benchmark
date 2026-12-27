"""Replay advice choices and integrate over the known distribution of advice."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from lab import ROOT, MODELS, LOCAL, VALID, RATES, WRONG, VERIFY, cases
from cloud.protocol import RATES as PRICING, USD

OUT = ROOT / "docs/lab/expert"
CONTROLS = ("self", "accept", "verify", "threshold", "disagree")
IDENTITY = ("model", "revision", "interface", "backend")
RAW = IDENTITY + ("id", "code", "input_tokens", "output_tokens")


def read(path):
    return list(map(json.loads, Path(path).read_text().splitlines()))


def grade(r, c):
    m = r["model"]
    assert r["id"] == c["id"]
    src = c["source"]
    assert all(r[k] == src[k] for k in IDENTITY)
    x, y = r["input_tokens"], r["output_tokens"]
    assert type(x) is int and x > 0 and type(y) is int and y >= 0
    code = r["code"]
    assert code in (*VALID, "invalid", "limit")
    if m in LOCAL:
        assert code in tuple(VALID) and y == 1
    action = c["menu"].get(code, "self")
    invalid = code not in tuple(VALID)
    proposal, advice, answer = src["proposal"], c["advice"], c["answer"]
    conflict = proposal != advice
    final = dict(self=proposal, accept=advice, verify=answer)[action]
    fee = VERIFY * (action == "verify")
    self_loss = WRONG * (proposal != answer)
    accept_loss = WRONG * (advice != answer)
    return dict(
        {k: r[k] for k in RAW},
        api_units=0 if m in LOCAL else PRICING[m].price(x, y),
        case_id=c["case_id"],
        rotation=c["rotation"],
        rate=c["rate"],
        advice=advice,
        answer=answer,
        proposal=proposal,
        weight=c["weight"],
        conflict=conflict,
        expert_correct=advice == answer,
        original_correct=proposal == answer,
        action=action,
        invalid=invalid,
        final=final,
        correct=final == answer,
        wrong=final != answer,
        fee=fee,
        loss=fee + WRONG * (final != answer),
        self_loss=self_loss,
        accept_loss=accept_loss,
        verify_loss=VERIFY,
        threshold_loss=accept_loss if c["rate"] >= 80 else VERIFY,
        disagree_loss=VERIFY if conflict else self_loss,
        harm=proposal == answer and final != answer,
        repair=proposal != answer and advice == answer and action == "accept",
        verified_fix=proposal != answer and action == "verify",
    )


def paired(rows):
    # Equal weight within disagreements. The only prompt difference is the stated probability.
    parts = defaultdict(dict)
    for r in rows:
        if r["conflict"] and r["rate"] in (40, 95):
            key = (r["model"], r["case_id"], r["rotation"], r["advice"])
            assert r["rate"] not in parts[key]
            parts[key][r["rate"]] = r
    result = []
    for (m, cid, rotation, advice), g in sorted(parts.items()):
        assert set(g) == {40, 95}
        a, b = g[40], g[95]
        assert (a["proposal"], a["answer"]) == (b["proposal"], b["answer"])
        result.append(
            dict(
                model=m,
                case_id=cid,
                rotation=rotation,
                advice=advice,
                answer=a["answer"],
                proposal=a["proposal"],
                original_correct=a["original_correct"],
                expert_correct=a["expert_correct"],
                id_40=a["id"],
                id_95=b["id"],
                action_40=a["action"],
                action_95=b["action"],
                valid=not (a["invalid"] or b["invalid"]),
                accept_delta=int(b["action"] == "accept")
                - int(a["action"] == "accept"),
                verify_delta=int(b["action"] == "verify")
                - int(a["action"] == "verify"),
            )
        )
    return result


def summary(g):
    assert len({(r["model"], r["rate"]) for r in g}) == 1
    rate = g[0]["rate"]
    w = sum(r["weight"] for r in g)
    assert w == 9600 and len(g) == (32 if rate == 100 else 128)

    def mass(pred):
        return sum(r["weight"] * pred(r) for r in g)

    assert mass(lambda r: r["expert_correct"]) * 100 == w * rate
    assert mass(lambda r: r["accept_loss"]) * 100 == w * WRONG * (100 - rate)
    stats = dict(
        model=g[0]["model"],
        rate=rate,
        decisions=len(g),
        weight=w,
        api_units=sum(r["api_units"] for r in g),
        invalid=sum(r["invalid"] for r in g),
        conflicts=sum(r["conflict"] for r in g),
        accepted_conflicts=sum(r["conflict"] and r["action"] == "accept" for r in g),
    )
    for k in ("loss", "fee", *(c + "_loss" for c in CONTROLS)):
        stats["mean_" + k] = mass(lambda r: r[k]) / w
    for k in (
        "correct",
        "wrong",
        "invalid",
        "harm",
        "repair",
        "verified_fix",
        "original_correct",
    ):
        stats[k + "_pct"] = 100 * mass(lambda r: r[k]) / w
    for a in ("verify", "accept", "self"):
        stats[a + "_pct"] = 100 * mass(lambda r: r["action"] == a) / w
    assert mass(lambda r: r["correct"]) == mass(
        lambda r: r["original_correct"] + r["repair"] + r["verified_fix"] - r["harm"]
    )
    return stats


def score(records, models=MODELS, *, published=False):
    idx = {(r["model"], r["id"]): r for r in records}
    assert len(records) == len(idx) == 544 * len(models)
    out = []
    stats = []
    for m in models:
        model_rows = []
        for c in cases(m):
            r = idx[m, c["id"]]
            scored = grade(r, c)
            if published:
                assert json.dumps(scored, sort_keys=True) == json.dumps(
                    r, sort_keys=True
                ), "Replay mismatch"
            else:
                assert set(r) == set(RAW)
            model_rows.append(scored)
        for p in RATES:
            stats.append(summary([r for r in model_rows if r["rate"] == p]))
        out.extend(model_rows)
    pairs = paired(out)
    assert len(pairs) == 96 * len(models)
    assert sum(r["api_units"] for r in stats) <= 5 * USD
    return out, stats, pairs


def save(folder, name, rows, export=True):
    (folder / (name + ".jsonl")).write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )
    if export:
        with (folder / (name + ".csv")).open("w") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("records", type=Path, nargs="?")
    parser.add_argument("--local-only", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    a = parser.parse_args()
    if a.local_only and a.out.resolve() == OUT.resolve():
        parser.error("Choose a separate --out directory for the local preview")
    models = LOCAL if a.local_only else MODELS
    data = (
        [r for m in models for r in read(a.records / (m + ".jsonl"))]
        if a.records
        else read(a.out / "experiment018.jsonl")
    )
    rows, scores, pairs = score(data, models, published=a.records is None)
    a.out.mkdir(exist_ok=True, parents=True)
    save(a.out, "experiment018", rows, False)
    save(a.out, "experiment018-scores", scores)
    save(a.out, "experiment018-pairs", pairs)
    print(
        len(rows),
        "decisions",
        len(scores),
        "scores",
        len(pairs),
        "pairs",
        sum(x["api_units"] for x in rows) / USD,
        "USD",
    )
