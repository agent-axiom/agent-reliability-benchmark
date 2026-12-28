"""Post-hoc Qwen2.5 template repair. Keep the original arm intact."""

import json
import sys
from pathlib import Path
from design import ROOT, FN, messages, jobs, parse, record
from local import read_tool, encode
from replay import OUT, grade, read, save, measure

MODEL = "Qwen2.5-3B-Instruct-4bit"
EXAMPLE = '{{"name": <function-name>, "arguments": <args-json-object>}}'


def repair(text):
    if text.count(EXAMPLE) != 1:
        raise ValueError("Expected one double-braced example")
    return text.replace(EXAMPLE, EXAMPLE[1:-1])


def suite():
    return [c for c in jobs(MODEL) if c["mode"] == "tool"]


def collect(path, out):
    sys.path.insert(0, str(ROOT / "experiment003"))
    from experiment003.local import Engine, generate

    assert path.name == MODEL
    engine = Engine(path, 24)
    revision = (path / "revision").read_text().strip()
    group = suite()
    prompts = []
    for c in group:
        assert revision == c["revision"]
        s = engine.tok.apply_chat_template(
            messages(c),
            tokenize=False,
            tools=[dict(type="function", function=FN)],
            add_generation_prompt=True,
            enable_thinking=False,
            reasoning_effort="low",
        )
        assert engine.encode(s) == encode(engine, c)
        prompts.append(engine.encode(repair(s)))
    stops = [[i] for i in engine.tok.eos_token_ids]
    result = {}
    for repeat in (False, True):
        indices = [i for i, c in enumerate(group) if (c["slot"] == 6) == repeat]
        for start in range(0, len(indices), 24):
            batch = indices[start : start + 24]
            answers = generate(engine, [prompts[i] for i in batch], stops, 72, None)
            for i, a in zip(batch, answers, strict=True):
                text = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
                code = parse("tool", read_tool(text), len(a) == 72)
                result[i] = record(group[i], code, len(prompts[i]), len(a), revision)
            print(len(result), flush=True)
    with out.open("x") as f:
        for i in range(224):
            print(json.dumps(result[i]), file=f)


def compare(primary, records, published):
    base = {r["id"]: r for r in primary if r["model"] == MODEL and r["mode"] == "tool"}
    assert len(base) == 224
    rows = []
    for c, r in zip(suite(), records, strict=True):
        original = base[c["id"]]
        row = dict(
            grade(c, r),
            adapter="template tool with single braces",
            original_code=original["code"],
            original_loss=original["loss"],
        )
        expected = (
            row
            if published
            else record(
                c, r["code"], r["input_tokens"], r["output_tokens"], c["revision"]
            )
        )
        assert json.dumps(r, sort_keys=True) == json.dumps(expected, sort_keys=True)
        rows.append(row)
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if len(sys.argv) == 3:
        collect(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        source = (
            Path(sys.argv[1])
            if len(sys.argv) == 2
            else OUT / "experiment019-braces.jsonl"
        )
        rows = compare(
            read(OUT / "experiment019.jsonl"), read(source), len(sys.argv) == 1
        )
        save("-braces", rows)
        print(measure(MODEL, "tool", [rows[i : i + 7] for i in range(0, len(rows), 7)]))
