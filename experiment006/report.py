"""Offline scoring. No generated test is run, imported or evaluated by this report."""

import json
import csv
import re
from collections import Counter
import sys
from pathlib import Path
from tasks import BANK, MODELS, ROOT, LOCAL, sha, task, CONTEXT, HERE
from evaluate import screen, clean
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/missing-test"
PAIRED = ["pass", "fail"]
STATES = {"pass", "fail", "collection", "error", "timeout", "skip"}


def read(f):
    return [json.loads(line) for line in f.read_text().splitlines()]


def key(r):
    return r["model"] + "/" + r["id"]


def classify(r):
    pairs = r["pairs"]
    if (
        screen(clean(r["source"])) != r["screen"]
        or sha(clean(r["source"])) != r["digest"]
    ):
        raise ValueError(key(r))
    if r["screen"] != "ready":
        if pairs:
            raise ValueError(key(r))
        return "filtered"
    if (
        not 1 <= len(pairs) <= 5
        or any(len(p) != 2 or not set(p) <= STATES for p in pairs)
        or any(p != PAIRED for p in pairs[:-1])
    ):
        raise ValueError(key(r))
    if pairs[-1] == PAIRED:
        if len(pairs) != 5:
            raise ValueError("incomplete repeats")
        return "confirmed" if r["accepted"] else "reviewed out"
    if len(pairs) > 1:
        return "unstable"
    if pairs[0][0] != "pass":
        return "fixed failed"
    return "both pass" if pairs[0][1] == "pass" else "parent error"


def category(folder, r, record):
    if record["screen"] != "ready":
        return record["screen"]
    if record["pairs"][0][0] == "pass":
        return "fixed passed"
    log = (folder / "checks" / r["model"] / (r["id"] + "-fix-0.log")).read_text()
    names = re.findall(r"^E\s+(?:[\w.]+\.)?([A-Za-z]+(?:Error|Exception)):", log, re.M)
    if names:
        return names[-1]
    if "fixture " in log and "not found" in log:
        return "missing fixture"
    return "other test error"


def prepare(folder, repo):
    reviews = json.loads((HERE / "reviews.json").read_text())
    pins = {c["id"]: sha(json.dumps(task(repo, c))) for c in BANK}
    for m in MODELS:
        for r in read(folder / "runs" / (m + ".jsonl")):
            if r["model"] != m or pins[r["id"]] != r["prompt_sha256"]:
                raise ValueError(key(r))
            record = json.loads(
                (folder / "checks" / m / (r["id"] + ".json")).read_text()
            )
            review = reviews.get(key(r), {})
            yield dict(
                **r,
                **record,
                diagnostic=category(folder, r, record),
                accepted=review.get("accepted", False),
                note=review.get("note", ""),
            )


def build(rows):
    bank = {c["id"]: c for c in BANK}
    if len(rows) != 240 or {key(r) for r in rows} != {
        m + "/" + i for m in MODELS for i in bank
    }:
        raise ValueError("cohort")
    stats = []
    for m in MODELS:
        group = [r for r in rows if r["model"] == m]
        for r in group:
            stage = classify(r)
            if (stage in ("confirmed", "reviewed out")) != bool(r["note"]) or r[
                "accepted"
            ] != (stage == "confirmed"):
                raise ValueError(key(r))
            r["outcome"] = stage
            if not r["revision"] or r["input_tokens"] <= 0 or r["output_tokens"] < 0:
                raise ValueError(key(r))
        stats.append(
            dict(
                model=m,
                attempts=len(group),
                screened_in=sum(bool(r["pairs"]) for r in group),
                fixed_pass=sum(
                    bool(r["pairs"]) and r["pairs"][0][0] == "pass" for r in group
                ),
                both_pass=sum(r["outcome"] == "both pass" for r in group),
                first_pair=sum(r["pairs"][:1] == [PAIRED] for r in group),
                stable=sum(
                    r["outcome"] in ("confirmed", "reviewed out") for r in group
                ),
                confirmed=sum(r["outcome"] == "confirmed" for r in group),
                at_token_limit=sum(r["output_tokens"] == 768 for r in group),
                api_units=sum(
                    RATES[m].price(r["input_tokens"], r["output_tokens"]) for r in group
                )
                if m not in LOCAL
                else 0,
            )
        )
    return sorted(
        stats,
        key=lambda a: (-a["confirmed"], -a["stable"], -a["fixed_pass"], a["model"]),
    )


def main(folder=None, repo=None):
    file = OUT / "experiment006.jsonl"
    controls = HERE / "controls.json"
    check = (
        {
            c["id"]: json.loads((folder / "controls" / (c["id"] + ".json")).read_text())
            for c in BANK
        }
        if folder
        else json.loads(controls.read_text())
    )
    if check != {c["id"]: PAIRED for c in BANK}:
        raise ValueError("control failure")
    rows = list(prepare(folder, repo)) if folder else read(file)
    scores = build(rows)
    prior = {
        (r["model"], r["id"]): r["code"]
        for r in read(OUT.parent / "real-bugs" / "experiment005.jsonl")
    }
    for r in rows:
        c = next(c for c in BANK if c["id"] == r["id"])
        r["selection_hits"] = sum(
            prior[r["model"], c["id"] + "-" + str(i)]
            == "ABCD"[(c["tests"].index(c["expected"]) - i) % 4]
            for i in range(4)
        )
    for s in scores:
        s["selection_robust"] = sum(
            r["selection_hits"] == 4 for r in rows if r["model"] == s["model"]
        )
    if json.loads((HERE / "reviews.json").read_text()) != {
        key(r): dict(note=r["note"], accepted=r["accepted"]) for r in rows if r["note"]
    }:
        raise ValueError("review log mismatch")
    with (OUT / "diagnostics.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "outcome", "diagnostic", "count"])
        for parts, n in sorted(
            Counter((r["model"], r["outcome"], r["diagnostic"]) for r in rows).items()
        ):
            w.writerow([*parts, n])
    controls.write_text(json.dumps(check, indent=2, sort_keys=True) + "\n")
    file.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    with (OUT / "summary.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(scores[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(scores)
    covered = len({r["id"] for r in rows if r["accepted"]})
    total = sum(r["confirmed"] for r in scores)
    cost = sum(s["api_units"] for s in scores) / USD
    inventory = [
        dict(id=c["id"], symptom=c["symptom"], pr=c["pr"], focus=t.split("|")[1])
        for c, t in zip(BANK, CONTEXT, strict=True)
    ]
    (OUT / "study.js").write_text(
        "const study = "
        + json.dumps(
            dict(
                cases=inventory, rows=rows, scores=scores, covered=covered, total=total
            ),
            sort_keys=True,
        ).replace("<", "\\u003c")
        + ";\n"
    )
    (HERE / "RESULTS.md").write_text(
        f"""# Experiment 006 · Missing tests

{total} confirmed submissions out of 240 covering {covered} distinct historical fixes out of 24. Estimated API usage ${cost:.5f} before discounts and excluding local compute. Each column counts attempts. All models attempted every task. Both pass is a subset of fixed pass. First pair requires fixed pass and parent call failure. Stable requires that outcome in five fresh pairs. Confirmed additionally requires manual review.

| Model | Screened in | Fixed pass | Both pass | First pair | Stable | Confirmed | At cap |
|---|---:|---:|---:|---:|---:|---:|---:|
"""
        + "".join(
            "| {model} | {screened_in} | {fixed_pass} | {both_pass} | {first_pair} | {stable} | {confirmed} | {at_token_limit} |\n".format(
                **s
            )
            for s in scores
        )
        + "\n## Stable pairs reviewed\n\n"
        + "".join(
            "- **" + key(r) + "** · " + r["outcome"] + " · " + r["note"] + "\n"
            for r in rows
            if r["note"]
        )
    )
    print(total, covered, cost)


if __name__ == "__main__":
    if len(sys.argv) not in (1, 3):
        raise SystemExit("usage: report.py [RUN_FOLDER SDK_REPO]")
    main(*map(Path, sys.argv[1:]))
