import sys
import json
from collections import defaultdict
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import lab
from chaos import hosted, local
from cloud.run import Ledger, credentials
from cloud.protocol import USD


def on_device(path, out):
    import mlx.core as mx

    m = path.name
    assert m in lab.LOCAL
    file = out / (m + ".jsonl")
    if file.exists():
        raise FileExistsError(file)
    engine = local.Engine(path, 12 if m.startswith("gpt") else 24)
    rev = (path / "revision").read_text().strip()
    jobs = [lab.Episode(c) for c in lab.cases(m)]
    stops = [[i] for i in engine.tok.eos_token_ids]
    for step in lab.STEPS:
        batches = defaultdict(list)
        for j in jobs:
            batches[j.allowed].append(j)
        for letters, group in batches.items():
            encoded = [engine.encode(a) for a in letters]
            assert all(len(a) == 1 for a in encoded)
            tokens = mx.array([a[0] for a in encoded])

            def mask(scores, tokens=tokens):
                return tokens[mx.argmax(scores[:, tokens], axis=-1)]

            ids = [local.prompt(engine, j) for j in group]
            answers = local.generate(engine, ids, stops, 1, mask)
            for j, x, a in zip(group, ids, answers, strict=True):
                word = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
                if word not in letters:
                    raise ValueError("mask failed")
                j.step(word)
                j.trace[-1].update(input_tokens=len(x), output_tokens=len(a))
        print(m, step, len(jobs), flush=True)
    with file.open("x") as f:
        for j in jobs:
            print(json.dumps(j.record(m, "mlx", rev)), file=f)


if __name__ == "__main__":
    mode, out, arg = sys.argv[1:]
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    if mode == "local":
        on_device(Path(arg), out)
    elif mode == "cloud":
        ledger = Ledger(out / "chaos.sqlite", 5 * USD)
        keys = credentials(Path(arg))

        def collect(m):
            hosted.collect(
                m, keys, ledger, out, 4 if m.startswith("gpt") else 2, lab.cases(m)
            )

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(collect, lab.CLOUD))
        print(ledger.status())
    else:
        raise SystemExit("Expected local or cloud")
