"""Optional local diagnostic. Independently decode one triple per defect without batching."""

import argparse
from pathlib import Path

from lab import LOCAL, VALID, Episode
from rotation import menu_cases
from replay import OUT, read
from chaos.local import Engine, prompt


def sample(cells):
    # Alternate rate and choice of setup, cycle over the three conflicting recommendations.
    for j in range(16):
        offset = 36 * j + 18 * (j % 2) + 9 * ((j // 2) % 2) + 3 * (j % 3)
        group = cells[offset : offset + 3]
        assert [c["offset"] for c in group] == [0, 1, 2]
        assert {c["case_id"] for c in group} == {f"T{j + 1:02d}"}
        yield group


def check(path, source):
    import mlx.core as mx

    m = path.name
    assert m in LOCAL
    data = [r for r in read(source) if r["model"] == m]
    assert len(data) == 576
    assert {r["revision"] for r in data} == {(path / "revision").read_text().strip()}
    ref = {(r["id"], r["offset"]): r for r in data}
    assert len(ref) == 576
    engine = Engine(path, 1)
    allowed = [engine.encode(k) for k in VALID]
    assert all(len(a) == 1 for a in allowed)
    matches = 0
    total = 0
    for group in sample(menu_cases(m)):
        inputs = [prompt(engine, Episode(c)) for c in group]
        assert len(set(map(tuple, inputs))) == 3
        for c, x in zip(group, inputs, strict=True):
            expected = ref[c["base_id"], c["offset"]]
            assert len(x) == expected["input_tokens"]
            logits = engine.model(mx.array([x]))[0, -1]
            scores = [logits[a[0]].item() for a in allowed]
            code = VALID[scores.index(max(scores))]
            matches += code == expected["code"]
            total += 1
            if code != expected["code"]:
                print(m, c["id"], expected["code"], code)
    print(m, matches, "matches out of", total)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("weights", type=Path)
    parser.add_argument("--source", type=Path, default=OUT / "experiment018-menu.jsonl")
    args = parser.parse_args()
    check(args.weights, args.source)
