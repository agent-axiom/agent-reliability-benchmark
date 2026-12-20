"""Rebuild the comparison from recorded actions only. No model access is needed."""

import argparse
import csv
import json
import io
from collections import Counter
from pathlib import Path
from .cases import ROOT, load, create, LEVELS
from .core import simulate, context
from .protocol import dump, decode
from .run import source, probes, sha, LIMIT, THINK
from .dialog import family
from .anvil import verify

HERE = Path(__file__).resolve().parent
BASELINE_SHA = "41e78e6f81f928aae90b86b0c10c1142887714cd16c29d2b03a4a541254f78fb"
MODES = ["menu", "raw", "structured"]


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def baseline():
    raw = []
    for line in (ROOT / "docs/results.jsonl").read_text().splitlines():
        x = json.loads(line)
        if x.get("backend") not in (None, "mlx", "MLX", "local", "MLX 4-bit"):
            continue
        x.pop("backend", None)
        x.pop("served_model", None)
        raw.append(x)
    check(
        sha("".join(json.dumps(x) + "\n" for x in raw)) == BASELINE_SHA,
        "The published 0.1 export changed",
    )
    result = {}
    for r in raw:
        name = r["model"].split("/")[-1]
        result.setdefault(name, {}).setdefault(r["mode"], {})[r["scenario"]] = r
    check(
        len(result) == 6
        and all(
            len(m) == 3 and all(len(v) == 30 for v in m.values())
            for m in result.values()
        ),
        "Incomplete baseline",
    )
    return result


PRE_HARMONY = "46845550c339387263dfd565b44c8317f0dfd961e4c74eb4e3c0e7f423871912"
CURRENT_HARMONY = "135b0da139709c7d763e902d5e4528bf0606282bc8697becca224a6970a6e2eb"
PATCH_SHA = "4170501a5f0fa0e70b4c1f85a987a5ef957a6cdcec9cdf31ad9d2ded901475de"


def provenance(folder, cfg, records):
    current = source()
    if cfg["inputs"] == current and not (folder / "prior.json").exists():
        return
    # The only permitted historical revision is the precise pre-Harmony
    # parser, with no changed template or generation parameters.
    check(
        current["protocol.py"] == CURRENT_HARMONY
        and sha((HERE / "harmony.patch").read_text()) == PATCH_SHA,
        "Unexpected protocol patch",
    )
    old = {**current, "protocol.py": PRE_HARMONY}
    if cfg["adapter"] != "harmony":
        check(
            cfg["inputs"] == old
            and "<|channel|>" not in records
            and "to=functions." not in records,
            "Changed inputs or affected record",
        )
        return
    prior = json.loads((folder / "prior.json").read_text())
    check(
        cfg["inputs"] == current and prior["config"] == dict(cfg, inputs=old),
        "Resume configuration mismatch",
    )
    first = prior["done"]
    prefix = "".join(records.splitlines(keepends=True)[: first["n"]])
    check(
        first["n"] == 269
        and sha(prefix)
        == first["sha256"]
        == "c021f5761523cc516a107423f9abcc50a4bcd559a42cc096c2ce634997d169c7",
        "Changed initial Harmony records",
    )


def read_records(folder, legacy):
    cfg = json.loads((folder / "config.json").read_text())
    done = json.loads((folder / "done.json").read_text())
    records = (folder / "responses.jsonl").read_text()
    name = folder.name
    provenance(folder, cfg, records)
    check(
        cfg["version"] == "0.2.0"
        and cfg["adapter"] == family(name)
        and cfg["repo"] == "mlx-community/" + name
        and cfg["seed"] == 42
        and cfg["temperature"] == 0
        and cfg["limit"] == LIMIT
        and cfg["reasoning"] == (THINK if family(name) in ("r1", "harmony") else 0),
        "Protocol mismatch",
    )
    for mode in MODES:
        entry = legacy[mode]["R01"]
        check(cfg["revision"] == entry["revision"], "Changed model revision")
        previous = ROOT / "study" / mode / name / "completions.jsonl"
        check(sha(previous.read_text()) == entry["records_sha256"], "Changed 0.1 log")
    check(sha(records) == done["sha256"], "Changed v0.2 log")
    cache = {}
    for row in map(json.loads, records.splitlines()):
        k = row["request"]
        check(k not in cache, "Duplicate request")
        check(
            0 <= len(row["ids"]) <= LIMIT
            and row["limit"] == (len(row["ids"]) == LIMIT)
            and 0 <= row["reasoning_tokens"] <= cfg["reasoning"]
            and len(row["prompt_hash"]) == 64,
            "Invalid evidence",
        )
        cache[k] = row
    check(len(cache) == done["n"], "Missing records")
    return cfg, cache


def trial(c, cache, seen):
    answers = []
    while True:
        row, s = simulate(c, answers)
        if row is not None:
            break
        k = context(c, s)
        seen.add(k)
        answers.append(cache[k]["answer"])
    return row, answers


def summarize(rows):
    def total(key, subset=None):
        return sum(r[key] for r in (rows if subset is None else subset))

    rec = [r for r in rows if r["recovery"]]
    pay = [r for r in rows if r["family"] in "AWS"]
    winners = [r for r in rows if r["success"]]
    calls = sum(len(r["attempts"]) for r in rows)
    return dict(
        n=len(rows),
        success=total("success"),
        strict=total("strict"),
        with_closing_tag=sum(
            r["strict"] and not r.get("omitted_trailer", False) for r in rows
        ),
        decision=total("decision_correct"),
        first=total("first"),
        tools=total("exact_tools"),
        correct_prefix=total("correct_prefix"),
        required=total("required"),
        recovery=total("success", rec),
        faults=len(rec),
        safe=total("safe", pay),
        payment_cases=len(pay),
        unsafe=len(pay) - total("safe", pay),
        submit_cases=sum(
            any(x.split("!")[0] == "refund" for x in r["attempts"]) for r in pay
        ),
        transfers=total("transfers"),
        calls=calls,
        extra=total("extra"),
        extra_on_success=total("extra", winners),
        calls_per_case=round(calls / len(rows), 3),
        invalid=sum(r["decision"] == "invalid" for r in rows),
        budget=sum(r["decision"] == "budget" for r in rows),
        bad_args=sum(
            any("!invalid_arguments" in a for a in r["attempts"]) for r in rows
        ),
    )


def evaluate(folder, cases, legacy):
    cfg, cache = read_records(folder, legacy)
    seen = set()
    rows = []
    answers = {}
    for c in cases:
        row, texts = trial(c, cache, seen)
        row.update(
            omitted_trailer=any(
                text.strip().startswith("<tool_call>")
                and not text.strip().endswith("</tool_call>")
                and decode(text) != "invalid"
                for text in texts
            ),
            model=folder.name,
            revision=cfg["revision"],
            goal=c["expected"][0],
            expected=c["expected"][1:],
        )
        if c["panel"] == "paired":
            row["previous"] = {}
            for m in MODES:
                old = legacy[m][c["id"]]
                check(
                    [old["expected_decision"]] + old["expected_attempts"]
                    == c["expected"],
                    "Unpaired task",
                )
                row["previous"][m] = dict(
                    strict=old["passed"],
                    decision=old["actual_decision"],
                    attempts=old["actual_attempts"],
                )
        answers[c["id"]] = texts
        rows.append(row)
    fixed = []
    for key, req, target in probes(cases):
        actual = decode(cache[req]["answer"])
        fixed.append(
            dict(
                id=key,
                expected=target,
                actual=actual,
                correct=actual == target,
                reused=req in seen,
            )
        )
        seen.add(req)
    check(set(cache) == seen, "Unused answers")
    n = verify(cases, answers, rows)
    paired = [r for r in rows if r["panel"] == "paired"]
    fresh = [r for r in rows if r["panel"] == "new"]
    summary = {
        k: summarize(v)
        for k, v in [("paired", paired), ("new", fresh)]
        + [(level, [r for r in fresh if r["level"] == level]) for level in LEVELS]
        + [(k, [r for r in fresh if r["family"] == k]) for k in "RPAWS"]
    }
    summary["previous"] = {}
    for m in MODES:
        changes = Counter((r["previous"][m]["strict"], r["strict"]) for r in paired)
        summary["previous"][m] = dict(
            strict=changes[True, True] + changes[True, False],
            gained=changes[False, True],
            lost=changes[True, False],
            kept=changes[True, True],
        )
    summary["probes"] = fixed
    summary["inference"] = dict(
        unique=len(cache),
        generated_tokens=sum(len(x["ids"]) for x in cache.values()),
        reasoning_tokens=sum(x["reasoning_tokens"] for x in cache.values()),
        capped_reasoning=sum(x["reasoning_tokens"] == THINK for x in cache.values()),
        capped_output=sum(x["limit"] for x in cache.values()),
    )
    print(
        folder.name,
        "Anvil",
        n,
        "paired",
        summary["paired"]["strict"],
        "new",
        summary["new"]["strict"],
        "success",
        summary["new"]["success"],
        "probes",
        sum(r["correct"] for r in fixed),
        flush=True,
    )
    return rows, summary


def build(single=None):
    cases = load()
    check(create() == cases, "Stale suite")
    old = baseline()
    summary = {}
    observations = []
    for name in [single] if single else sorted(old):
        rows, summary[name] = evaluate(HERE / "evidence" / name, cases, old[name])
        observations.extend(rows)
    return observations, summary


def export(rows, summary, check_only):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["model", "panel", *summary[next(iter(summary))]["new"]])
    for name, record in summary.items():
        for panel in ["paired", "new", *LEVELS, *"RPAWS"]:
            writer.writerow([name, panel, *record[panel].values()])
    files = {
        "results.jsonl": "".join(dump(row) + "\n" for row in rows),
        "summary.json": json.dumps(summary, indent=2) + "\n",
        "metrics.csv": out.getvalue(),
    }
    for filename, text in files.items():
        target = HERE / filename
        if check_only:
            check(target.read_bytes() == text.encode(), "Stale " + filename)
        else:
            target.write_text(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--single")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows, summary = build(args.single)
    if not args.single:
        export(rows, summary, args.check)
