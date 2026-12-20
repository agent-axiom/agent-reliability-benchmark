"""MLX direct answer batches, no reuse of model replies."""

import argparse
import json
import sys
from pathlib import Path
from protocol import LOCAL, jobs, messages, parse, score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench02.run import Engine


def prompt(engine, job):
    text = engine.tok.apply_chat_template(
        messages(*job),
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
        reasoning_effort="low",
    )
    if engine.kind == "harmony":
        assert text.endswith("<|start|>assistant")
        text += "<|channel|>final<|message|>"
    if engine.kind == "r1":
        assert text.endswith("<think>\n")
        text += "</think>\n\n"
    return engine.encode(text)


def generate(engine, ids, stops):
    # First checkpoint ran without KV reuse. Cache only the exact system prefix
    # for later checkpoints, never a completion or an entire observation.
    if engine.name == LOCAL[0]:
        return engine.generate(ids, None, 12, stops)
    import mlx.core as mx
    from mlx_lm.models.cache import make_prompt_cache
    from mlx_lm.generate import BatchGenerator

    prefix = []
    for same in zip(*ids):
        if len(set(same)) > 1:
            break
        prefix.append(same[0])
    prefix = prefix[:-8]
    if not prefix:
        return engine.generate(ids, None, 12, stops)
    key = tuple(prefix)
    if key not in engine.prefix:
        cache = make_prompt_cache(engine.model)
        mx.eval(engine.model(mx.array([prefix]), cache=cache))
        engine.prefix[key] = cache
    cache = engine.prefix[key]
    batch = BatchGenerator(
        engine.model,
        stop_tokens=stops,
        prefill_batch_size=engine.batch,
        completion_batch_size=engine.batch,
        prefill_step_size=512,
    )
    try:
        uids = batch.insert(
            [x[len(prefix) :] for x in ids], [12] * len(ids), caches=[cache] * len(ids)
        )
        outputs = {u: [] for u in uids}
        while steps := batch.next_generated():
            for step in steps:
                if step.finish_reason != "stop":
                    outputs[step.uid].append(step.token)
        return [outputs[u] for u in uids]
    finally:
        batch.close()


def main(path, output):
    assert path.name in LOCAL
    engine = Engine(path, 12 if path.name.startswith("gpt") else 24)
    stops = [[i] for i in engine.tok.eos_token_ids]
    if engine.kind == "harmony":
        stops.append(engine.encode("<|return|>"))
    queue = jobs()
    if path.name != LOCAL[0]:
        queue.sort(key=lambda job: job[2] in ("checklist", "hybrid"))
    revision = (path / "revision").read_text().strip()
    with output.open("x") as f:
        for offset in range(0, len(queue), 50):
            part = queue[offset : offset + 50]
            ids = [prompt(engine, job) for job in part]
            outputs = generate(engine, ids, stops)
            for job, tokens, answer in zip(part, ids, outputs, strict=True):
                word = engine.tok.backend_tokenizer.decode(
                    answer, skip_special_tokens=False
                )
                row = score(*job, parse(word, len(answer) == 12))
                row.update(
                    model=path.name,
                    revision=revision,
                    backend="mlx",
                    input_tokens=len(tokens),
                    output_tokens=len(answer),
                )
                print(json.dumps(row), file=f)
            f.flush()
            print(path.name, offset + len(part), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.path, args.output)
