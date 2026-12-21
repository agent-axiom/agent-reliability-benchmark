"""Build the public report offline, from recorded decisions only."""

import sys
import json
import csv
from pathlib import Path
from lab import BANK, short, cases, VALID, Episode
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment001.protocol import LOCAL, CLOUD  # noqa: E402
from cloud.protocol import RATES, USD  # noqa: E402

OUT = ROOT / "docs/lab/real-bugs"
MODELS = CLOUD + LOCAL
CONTROLS = ("First option", "Longest name", "Word overlap")


def read(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def validate(rows):
    bank = {c["id"]: c for c in cases()}
    data = {}
    for r in rows:
        m = r["model"]
        c = bank[r["id"]]
        key = m, c["id"]
        if (
            m not in MODELS
            or key in data
            or r["code"] not in (*VALID, "invalid", "limit")
        ):
            raise ValueError(key)
        mode = (
            "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
        )
        e = Episode(c, None, mode)
        e.step(r["code"])
        for k in ("input_tokens", "output_tokens"):
            if type(r[k]) is not int or r[k] < int(k == "input_tokens"):
                raise ValueError(k)
            e.trace[0][k] = r[k]
        if not r["revision"] or r != e.record(
            m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"]
        ):
            raise ValueError(key)
        data[key] = r
    if len(data) != 960:
        raise ValueError(len(data))
    return [data[m, i] for m in MODELS for i in bank]


def baseline(m, c):
    def words(s):
        return set(re.findall("[a-z]{3,}", s.lower()))

    if m == CONTROLS[0]:
        return "A"

    def rank(code):
        name = c["options"][code]
        if m == CONTROLS[1]:
            return len(name)
        return len(words(name) & words(c["symptom"]))

    return max(VALID, key=rank)


def score(m, choices, records):
    outcomes = []
    for c in records:
        codes = [choices[c["id"] + "-" + str(r)] for r in range(4)]
        indices = [
            (VALID.index(code) + r) % 4 if code in tuple(VALID) else -1
            for r, code in enumerate(codes)
        ]
        hits = [
            i >= 0 and c["before"][i] == "failure" and c["after"][i] == "pass"
            for i in indices
        ]
        outcomes.append(dict(id=c["id"], codes=codes, indices=indices, hits=hits))
    return dict(
        model=m,
        robust=sum(all(x["hits"]) for x in outcomes),
        original=sum(x["hits"][0] for x in outcomes),
        hits=sum(sum(x["hits"]) for x in outcomes),
        changed=sum(len(set(x["indices"])) > 1 for x in outcomes),
        invalid=sum(x["indices"].count(-1) for x in outcomes),
    ), outcomes


def dump(path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def main(folder=None):
    file = OUT / "experiment005.jsonl"
    evidence = OUT / "experiment005-cases.jsonl"
    rows = validate(
        [r for m in MODELS for r in read(folder / "models" / (m + ".jsonl"))]
        if folder
        else read(file)
    )
    if folder:
        records = []
        for c in BANK:
            a, b = [
                json.loads((folder / d / c["id"] / "result.json").read_text())
                for d in ("confirmed", "native")
            ]
            for k in ("before", "after"):
                if a[k] != b[k]:
                    raise ValueError(c["id"])
            orig = b.pop("original")
            records.append(
                dict(
                    **c,
                    **b,
                    **{
                        "original_" + k: orig.get(k, 0)
                        for k in ("failure", "error", "pass", "skipped", "absent")
                    },
                )
            )
    else:
        records = read(evidence)
    assert len(records) == len(BANK) == 24
    for c, x in zip(BANK, records):
        assert all(c[k] == x[k] for k in c)
        assert (
            x["before"]
            == ["failure" if t == c["expected"] else "pass" for t in c["tests"]]
            and x["after"] == ["pass"] * 4
        )
    dump(file, rows)
    dump(evidence, records)
    stats = []
    details = {}
    for m in MODELS + CONTROLS:
        choices = (
            {r["id"]: r["code"] for r in rows if r["model"] == m}
            if m in MODELS
            else {c["id"]: baseline(m, c) for c in cases()}
        )
        summary, details[m] = score(m, choices, records)
        stats.append(summary)
    stats.sort(key=lambda s: (s["model"] in CONTROLS, -s["robust"], -s["hits"]))
    with (OUT / "summary.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(stats[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(stats)
    (OUT / "data.js").write_text(
        "const study = "
        + json.dumps(
            dict(
                stats=stats,
                details=details,
                cases=[dict(**r, names=list(map(short, r["tests"]))) for r in records],
            ),
            sort_keys=True,
        )
        + ";\n"
    )
    cost = (
        sum(
            RATES[r["model"]].price(r["input_tokens"], r["output_tokens"])
            for r in rows
            if r["model"] in CLOUD
        )
        / USD
    )
    print("Estimated USD", cost)
    (ROOT / "experiment005/RESULTS.md").write_text(
        "# Historical test selection · 005\n\n960 fresh decisions. Estimated hosted usage $%.5f before discounts, excluding unmetered retries. Last three rows are controls. A changed selection means a different test or invalid response across orders.\n\n"
        % cost
        + "| Setup | All orders /24 | First order /24 | Total /96 | Changed /24 | Invalid /96 |\n|---|---:|---:|---:|---:|---:|\n"
        + "".join(
            "| {model} | {robust} | {original} | {hits} | {changed} | {invalid} |\n".format(
                **s
            )
            for s in stats
        )
        + "\n## Evidence by upstream pull request\n\nEach selected test failed on the parent and passed on the fixed source in two focused runs. The original module ran separately against the parent. Other failures can be environmental or unrelated. An absent file means the path did not exist on the parent.\n\n| Case | Symptom | Parent module passed / failed / errors / skipped / absent |\n|---|---|---|\n"
        + "".join(
            "| [{id}](https://github.com/openai/openai-agents-python/pull/{pr}) | {symptom} | {original_pass} / {original_failure} / {original_error} / {original_skipped} / {original_absent} |\n".format(
                **x
            )
            for x in records
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
