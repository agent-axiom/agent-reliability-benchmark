"""Fresh MLX calls, batched across defects within each condition."""

import json
import re
import sys
from pathlib import Path
from design import ROOT, LOCAL, PILOT, jobs, messages, record


def encode(engine, c):
    s = engine.tok.apply_chat_template(
        messages(c),
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
        reasoning_effort="low",
    )
    if engine.kind == "harmony":
        s = re.sub(
            r"(?m)^Current date: \d{4}-\d{2}-\d{2}$", "Current date: 2026-12-28", s
        )
        assert s.endswith("<|start|>assistant")
        s += "<|channel|>final<|message|>"
    if engine.kind == "r1":
        assert s.endswith("<think>\n")
        s += "</think>\n\n"
    return engine.encode(s)


def main(path, out):
    sys.path.insert(0, str(ROOT / "experiment003"))
    from experiment003.local import Engine, generate

    m = path.name
    dest = out / (m + ".jsonl")
    assert m in LOCAL
    cells = list(jobs(m))
    revision = (path / "revision").read_text().strip()
    assert len(cells) == 256 and all(c["revision"] == revision for c in cells)
    if dest.exists():
        assert [json.loads(line)["id"] for line in dest.read_text().splitlines()] == [
            c["id"] for c in cells
        ]
        return
    engine = Engine(path, 12 if m.startswith("gpt") else 24)
    import mlx.core as mx

    ids = [engine.encode(a) for a in "ABCD"]
    assert all(len(t) == 1 for t in ids)
    tokens = mx.array([t[0] for t in ids])

    def mask(scores):
        return tokens[mx.argmax(scores[:, tokens], axis=-1)]

    stops = [[i] for i in engine.tok.eos_token_ids]
    if engine.kind == "harmony":
        stops.extend([engine.encode("<|return|>"), engine.encode("<|call|>")])
    results = {}
    for k in PILOT:
        group = [c for c in cells if c["arm"] == k]
        cap = group[0]["cap"]
        assert len(group) == 128 and all(c["cap"] == cap for c in group)
        for i in range(0, len(group), engine.batch):
            batch = group[i : i + engine.batch]
            prompts = [encode(engine, c) for c in batch]
            answers = generate(engine, prompts, stops, cap, mask)
            for c, p, a in zip(batch, prompts, answers, strict=True):
                text = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
                results[c["id"]] = record(c, text, False, len(p), len(a), revision)
        print(m, k, cap, len(results), flush=True)
    assert len(results) == 256
    with dest.open("x") as f:
        for c in cells:
            print(json.dumps(results[c["id"]]), file=f)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
