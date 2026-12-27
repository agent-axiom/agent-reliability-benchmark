"""Post hoc, local-only action-menu rotation check. No API or network needed."""

import argparse
from collections import Counter
from itertools import groupby
from pathlib import Path
import json

from lab import Episode, VALID, cases
from replay import grade, read

MODEL = "DeepSeek-R1-Distill-Qwen-7B-4bit"


def batches():
    # One matched action on each of 192 conflicts plus two cyclic shifts.
    # Include the original menu again to measure any batching discrepancies.
    for _, group in groupby(cases(MODEL), key=lambda c: (c["case_id"], c["rotation"])):
        items = []
        for c in group:
            if c["rate"] not in (40, 95) or c["advice"] == c["source"]["proposal"]:
                continue
            values = tuple(c["menu"].values())
            for offset in (0, 1, 2):
                order = values[offset:] + values[:offset]
                items.append(
                    dict(c, menu=dict(zip(VALID, order, strict=True)), offset=offset)
                )
        assert len(items) == 18
        yield items


def infer(path, f):
    import mlx.core as mx
    from chaos import local

    assert path.name == MODEL
    revision = (path / "revision").read_text().strip()
    engine = local.Engine(path, 24)
    encoded = [engine.encode(k) for k in VALID]
    assert all(len(x) == 1 for x in encoded)
    tokens = mx.array([x[0] for x in encoded])
    stops = [[i] for i in engine.tok.eos_token_ids]

    def mask(scores):
        return tokens[mx.argmax(scores[:, tokens], axis=-1)]

    output = []
    for items in batches():
        jobs = [Episode(c) for c in items]
        ids = [local.prompt(engine, j) for j in jobs]
        answers = local.generate(engine, ids, stops, 1, mask)
        for j, x, a in zip(jobs, ids, answers, strict=True):
            code = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
            j.step(code)
            j.trace[0].update(input_tokens=len(x), output_tokens=len(a))
            r = grade(j.record(MODEL, "mlx", revision), j.c)
            output.append(dict(r, offset=j.c["offset"]))
        print(len(output), flush=True)
    assert len(output) == 576
    with f.open("x") as stream:
        for r in output:
            print(json.dumps(r, sort_keys=True), file=stream)


def check(f, primary):
    rows = read(f)
    base = {r["id"]: r for r in read(primary) if r["model"] == MODEL}
    assert len(base) == 544
    items = [c for batch in batches() for c in batch]
    for r, c in zip(rows, items, strict=True):
        assert r == dict(grade(r, c), offset=c["offset"])
        assert r["conflict"] and r["rate"] in (40, 95)
    groups = [rows[i : i + 3] for i in range(0, len(rows), 3)]
    assert len(groups) == 192
    return dict(
        rerun=sum(g[0]["action"] == base[g[0]["id"]]["action"] for g in groups),
        letter=sum(len({r["code"] for r in g}) == 1 for g in groups),
        action=sum(len({r["action"] for r in g}) == 1 for g in groups),
        total=len(groups),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("primary", type=Path)
    ap.add_argument("--weights", type=Path)
    args = ap.parse_args()
    if args.weights:
        infer(args.weights, args.output)
    print(check(args.output, args.primary))
    rows = read(args.output)
    for p in (40, 95):
        a = [r for r in rows if r["rate"] == p]
        print(p, len(a), Counter(r["code"] for r in a), Counter(r["action"] for r in a))
