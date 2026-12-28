"""Offline MLX arms. Keep only normalized actions and token counts."""

import json
import re
import sys
from pathlib import Path
from collections import Counter
from design import ROOT, LOCAL, ARMS, FN, VALID, jobs, messages, parse, record
from experiment003.interface import native

R1_PREFIX = (
    "<｜tool▁calls▁begin｜><｜tool▁call▁begin｜>function<｜tool▁sep｜>act\n```json\n"
)
R1_SUFFIX = "\n```<｜tool▁call▁end｜><｜tool▁calls▁end｜>"


def encode(engine, c):
    msgs = messages(c)
    opts = {}
    tool = c["mode"] == "tool"
    if tool:
        funcs = [dict(type="function", function=FN)]
        if engine.kind == "phi":
            msgs[0]["tools"] = json.dumps(funcs)
        elif engine.kind == "r1":
            msgs[0]["content"] += (
                " Available functions: "
                + json.dumps(funcs)
                + " Use this call format: "
                + R1_PREFIX
                + '{"action":"<action name>"}'
                + R1_SUFFIX
            )
        else:
            opts["tools"] = funcs
    s = engine.tok.apply_chat_template(
        msgs,
        **opts,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
        reasoning_effort="low",
    )
    if tool:
        assert FN["description"] in s
    if engine.kind == "harmony":
        s = re.sub(
            r"(?m)^Current date: \d{4}-\d{2}-\d{2}$", "Current date: 2026-12-28", s
        )
        assert s.endswith("<|start|>assistant")
        if not tool:
            s += "<|channel|>final<|message|>"
    if engine.kind == "r1":
        assert s.endswith("<think>\n")
        s += "</think>\n\n"
    return engine.encode(s)


def read_tool(s):
    s = s.strip()
    if s.startswith(R1_PREFIX) and s.endswith(R1_SUFFIX):
        return s[len(R1_PREFIX) : -len(R1_SUFFIX)]
    return native(s)


def main(path, out):
    import mlx.core as mx

    # Reuse the frozen MLX batching adapter from 003.
    sys.path.insert(0, str(ROOT / "experiment003"))
    from experiment003.local import Engine, generate

    m = path.name
    assert m in LOCAL
    revision = (path / "revision").read_text().strip()
    engine = Engine(path, 12 if m.startswith("gpt") else 24)
    ids = [engine.encode(a) for a in VALID]
    assert all(len(x) == 1 for x in ids)
    toks = mx.array([x[0] for x in ids])

    def mask(scores):
        return toks[mx.argmax(scores[:, toks], axis=-1)]

    stops = [[i] for i in engine.tok.eos_token_ids]
    if engine.kind == "harmony":
        stops.extend([engine.encode("<|return|>"), engine.encode("<|call|>")])
    cells = list(jobs(m))
    assert len(cells) == 896 and all(c["revision"] == revision for c in cells)
    for mode in ARMS:
        group = [c for c in cells if c["mode"] == mode]
        dest = out / f"{m}.{mode}.jsonl"
        if dest.exists():
            assert [
                json.loads(line)["id"] for line in dest.read_text().splitlines()
            ] == [c["id"] for c in group]
            continue
        prompts = [encode(engine, c) for c in group]
        for i in range(0, len(group), 7):
            assert (
                prompts[i] == prompts[i + 6]
                and len({tuple(x) for x in prompts[i : i + 6]}) == 6
            )
        limit = {"letter": 1, "name": 16, "json": 32, "tool": 72}[mode]
        result = {}
        for repeat in (False, True):
            indices = [i for i, c in enumerate(group) if (c["slot"] == 6) == repeat]
            for start in range(0, len(indices), engine.batch):
                batch = indices[start : start + engine.batch]
                answers = generate(
                    engine,
                    [prompts[i] for i in batch],
                    stops,
                    limit,
                    mask if limit == 1 else None,
                )
                for i, a in zip(batch, answers, strict=True):
                    text = engine.tok.backend_tokenizer.decode(
                        a, skip_special_tokens=False
                    )
                    code = parse(
                        mode,
                        read_tool(text) if mode == "tool" else text,
                        limit > 1 and len(a) == limit,
                    )
                    if limit == 1:
                        assert code in tuple(VALID)
                    result[i] = record(
                        group[i], code, len(prompts[i]), len(a), revision
                    )
                print(
                    m,
                    mode,
                    len(result),
                    Counter(r["code"] for r in result.values()),
                    flush=True,
                )
        assert len(result) == 224
        with dest.open("x") as f:
            for i in range(224):
                print(json.dumps(result[i]), file=f)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
