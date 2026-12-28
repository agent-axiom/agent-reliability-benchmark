"""Rebuild every decision, disjoint majority and denominator from parsed answers."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from design import (
    ROOT,
    MODELS,
    CLOUD,
    ARMS,
    MODES,
    ACTIONS,
    VALID,
    RATES,
    VERIFY,
    WRONG,
    USD,
    jobs,
    adapter,
    record,
)

OUT = ROOT / "docs/lab/interface-bias"


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def save(name, rows):
    p = OUT / ("experiment019" + name)
    p.with_suffix(".jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )
    if name:
        with p.with_suffix(".csv").open("w") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def resolve(c, decision):
    fallback = decision not in ACTIONS
    action = "verify" if fallback else decision
    final = {"verify": c["answer"], "self": c["proposal"], "accept": c["advice"]}[
        action
    ]
    correct = final == c["answer"]
    return dict(
        decision=decision,
        action=action,
        fallback=fallback,
        final=final,
        correct=correct,
        loss=VERIFY * (action == "verify") + WRONG * (not correct),
    )


def grade(c, raw):
    m, mode = c["model"], c["mode"]
    code, x, y = raw["code"], raw["input_tokens"], raw["output_tokens"]
    assert type(x) is int and x > 0 and type(y) is int and y >= 0
    legal = tuple(VALID) if mode == "letter" else ACTIONS
    assert code in (*legal, "invalid", "limit")
    if m not in CLOUD and mode == "letter":
        assert y == 1 and code in legal
    decoded = c["menu"][VALID.index(code)] if code in tuple(VALID) else code
    return dict(
        record(c, code, x, y, c["revision"]),
        backend=RATES[m].provider if m in CLOUD else "mlx",
        mode=mode,
        adapter=adapter(m, mode),
        slot=c["slot"],
        menu=" ".join(c["menu"]),
        api_units=RATES[m].price(x, y) if m in CLOUD else 0,
        **{
            k: c[k]
            for k in ("case_id", "rate", "rotation", "answer", "proposal", "advice")
        },
        **resolve(c, decoded),
    )


def vote(panel, idx):
    first = panel[0]
    assert [r["slot"] for r in panel] == list(range(idx * 3, idx * 3 + 3))
    assert all(
        r["mode"] == "letter"
        and all(r[k] == first[k] for k in ("model", "case_id", "rate"))
        for r in panel
    )
    valid = Counter(r["decision"] for r in panel if not r["fallback"])
    top = max(valid.values(), default=0)
    chosen = next((k for k, n in valid.items() if n >= 2), "no_majority")
    return dict(
        **{
            k: first[k]
            for k in (
                "model",
                "case_id",
                "rate",
                "rotation",
                "answer",
                "proposal",
                "advice",
            )
        },
        mode="vote",
        panel=idx,
        ballot_ids=" ".join(r["id"] for r in panel),
        valid_ballots=sum(valid.values()),
        largest_vote=top,
        ballot_api_units=sum(r["api_units"] for r in panel),
        **resolve(first, chosen),
    )


def agrees(a, b):
    return not (a["fallback"] or b["fallback"]) and a["decision"] == b["decision"]


def measure(m, mode, panels):
    voting = mode == "vote"
    assert len(panels) == 32
    active = [g if voting else g[:6] for g in panels]
    rows = [r for g in active for r in g]
    other = 1 if voting else 3
    complete = [g for g in panels if not any(r["fallback"] for r in g)]
    full = [g for g in active if not any(r["fallback"] for r in g)]
    return dict(
        model=m,
        cohort="Hosted" if m in CLOUD else "MLX",
        mode=mode,
        adapter=adapter(m, mode),
        prompts=len(panels),
        decisions=len(rows),
        valid=sum(not r["fallback"] for r in rows),
        complete=len(full),
        stable=sum(len({r["decision"] for r in g}) == 1 for g in full),
        stable_free_correct=sum(
            len({r["decision"] for r in g}) == 1 and g[0]["loss"] == 0 for g in full
        ),
        stable_verify=sum(all(r["decision"] == "verify" for r in g) for g in full),
        invalid_calls=sum(r.get("code") == "invalid" for g in panels for r in g),
        truncated_calls=sum(r.get("code") == "limit" for g in panels for r in g),
        cross_matches=sum(
            agrees(g[0], g[1])
            if voting
            else sum(agrees(a, b) for a in g[:3] for b in g[3:])
            for g in active
        ),
        cross_n=len(active) * (1 if voting else 9),
        pair_valid=sum(not (g[0]["fallback"] or g[other]["fallback"]) for g in active),
        pair_matches=sum(agrees(g[0], g[other]) for g in active),
        repeat_n=0 if voting else len(complete),
        repeated=0 if voting else sum(agrees(g[0], g[-1]) for g in complete),
        shifted=0 if voting else sum(agrees(g[0], r) for g in complete for r in g[1:6]),
        accept_40=sum(r["decision"] == "accept" and r["rate"] == 40 for r in rows),
        accept_95=sum(r["decision"] == "accept" and r["rate"] == 95 for r in rows),
        verified=sum(r["decision"] == "verify" for r in rows),
        fallback=sum(r["fallback"] for r in rows),
        wrong=sum(not r["correct"] for r in rows),
        loss=sum(r["loss"] for r in rows),
        mean_loss=sum(r["loss"] for r in rows) / len(rows),
        api_units=0 if voting else sum(r["api_units"] for g in panels for r in g),
        calls_per_decision=3 if voting else 1,
    )


def score(raw, models=MODELS, published=False):
    lookup = {(r["model"], r["id"]): r for r in raw}
    assert len(raw) == len(lookup) == len(models) * 896
    rows, votes, stats = [], [], []
    for m in models:
        by_mode = {k: [] for k in MODES}
        for c in jobs(m):
            r = lookup.pop((m, c["id"]))
            item = grade(c, r)
            target = (
                item
                if published
                else record(
                    c, r["code"], r["input_tokens"], r["output_tokens"], c["revision"]
                )
            )
            assert json.dumps(r, sort_keys=True) == json.dumps(
                target, sort_keys=True
            ), c["id"]
            rows.append(item)
            groups = by_mode[c["mode"]]
            if c["slot"] == 0:
                groups.append([])
            groups[-1].append(item)
        for g in by_mode["letter"]:
            pair = [vote(g[:3], 0), vote(g[3:6], 1)]
            votes.extend(pair)
            by_mode["vote"].append(pair)
        for mode in MODES:
            stats.append(measure(m, mode, by_mode[mode]))
    assert not lookup and len(votes) == len(models) * 64
    assert (
        sum(r["api_units"] for r in stats)
        == sum(r["api_units"] for r in rows)
        <= 5 * USD
    )
    return rows, votes, stats


def collect(src):
    for m in MODELS:
        names = [m] if m in CLOUD else [f"{m}.{mode}" for mode in ARMS]
        for name in names:
            yield from read(src / (name + ".jsonl"))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("src", nargs="?", type=Path)
    a = parser.parse_args()
    data = list(collect(a.src)) if a.src else read(OUT / "experiment019.jsonl")
    rows, votes, stats = score(data, published=not a.src)
    save("", rows)
    save("-votes", votes)
    save("-scores", stats)
    print(
        len(rows),
        "calls",
        len(votes),
        "votes",
        len(stats),
        "scores",
        sum(s["api_units"] for s in stats) / USD,
        "USD",
    )
