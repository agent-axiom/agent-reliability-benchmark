"""Exploratory R1 reasoning budget check, isolated from the scored runs."""

import json
import argparse
from pathlib import Path
from unittest.mock import patch
from . import run
from .cases import load
from .protocol import decode, dump
from .evaluate import HERE, check

NAME = "DeepSeek-R1-Distill-Qwen-7B-4bit"
BUDGETS = (96, 384)


def generate(path, output):
    check(
        path.name == NAME
        and (path / "revision").read_text().strip()
        == json.loads((HERE / "evidence" / NAME / "config.json").read_text())[
            "revision"
        ],
        "Wrong model",
    )
    engine = run.Engine(path, 8)
    prepared = [(req, *engine.prepare(req)) for _, req, _ in run.probes(load())]
    with output.open("x") as f:
        for op in ("track", "count", "refund", "resume"):
            group = [t for t in prepared if t[1] == op]
            for budget in BUDGETS:
                with patch.object(run, "THINK", budget):
                    for row in engine.infer(group):
                        print(dump(dict(budget=budget, **row)), file=f, flush=True)
                print(op, budget, len(group), flush=True)


def summarize(path):
    records = list(map(json.loads, path.read_text().splitlines()))
    lookup = {(r["request"], r["budget"]): r for r in records}
    check(len(records) == len(lookup) == 30, "Incomplete paired diagnostic")
    base = {
        r["request"]: r["prompt_hash"]
        for r in map(
            json.loads,
            (HERE / "evidence" / NAME / "responses.jsonl").read_text().splitlines(),
        )
    }
    rows = []
    for key, req, expected in run.probes(load()):
        for b in BUDGETS:
            record = lookup[req, b]
            check(
                record["prompt_hash"] == base[req] and record["reasoning_tokens"] <= b,
                "Unpaired input",
            )
            result = decode(record["answer"])
            rows.append(
                dict(
                    id=key,
                    budget=b,
                    correct=expected == result,
                    invalid=result == "invalid",
                    capped=record["reasoning_tokens"] == b,
                )
            )
    return {
        b: {
            k: sum(r[k] for r in rows if r["budget"] == b)
            for k in ("correct", "invalid", "capped")
        }
        for b in BUDGETS
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--weights", type=Path)
    p.add_argument("--file", type=Path, default=HERE / "r1-ablation.jsonl")
    args = p.parse_args()
    if args.weights:
        generate(args.weights / NAME, args.file)
    print(summarize(args.file))
