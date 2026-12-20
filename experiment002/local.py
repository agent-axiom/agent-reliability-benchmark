"""MLX direct answer batches, no reuse of model replies."""

import json
import sys
from pathlib import Path
import tempfile
from protocol import Trial, parse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench02.run import Engine
from experiment001.protocol import LOCAL


def prompt(engine, job):
    text = engine.tok.apply_chat_template(
        job.messages(),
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
        if len(engine.prefix) > 2:
            engine.prefix.clear()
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
    revision = (path / "revision").read_text().strip()
    with output.open("x") as f, tempfile.TemporaryDirectory() as tmp:
        for group in (("base", "gate", "state"), ("checklist", "hybrid")):
            active = [
                Trial(i, arm, Path(tmp) / f"{arm}-{i}")
                for arm in group
                for i in range(30)
            ]
            while active:
                inputs = [prompt(engine, t) for t in active]
                outputs = generate(engine, inputs, stops)
                for t, tokens, answer in zip(active, inputs, outputs, strict=True):
                    word = engine.tok.backend_tokenizer.decode(
                        answer, skip_special_tokens=False
                    )
                    t.step(parse(word, len(answer) == 12))
                    t.trace[-1].update(
                        input_tokens=len(tokens), output_tokens=len(answer)
                    )
                    if t.done:
                        print(
                            json.dumps(
                                dict(
                                    model=path.name,
                                    backend="mlx",
                                    revision=revision,
                                    **t.result(),
                                )
                            ),
                            file=f,
                        )
                f.flush()
                active = [t for t in active if not t.done]
                print(group, len(active), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
