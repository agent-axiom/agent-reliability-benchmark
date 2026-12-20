"""Export isolated model journals and rebuild all scores without API credentials."""

import argparse
import csv
import io
import json
import sqlite3
from contextlib import closing
from statistics import median
from math import ceil
from pathlib import Path

from bench02.anvil import verify
from bench02.cases import load
from bench02.core import simulate
from bench02.evaluate import summarize
from bench02.protocol import dump
from .protocol import (
    LIMIT,
    ROOT,
    RATES,
    USD,
    VERSION,
    identity,
    protocol_id,
    request_bytes,
    sha,
    require,
    counter,
    normalize,
)
from .run import DB, MAX_COST
from .cohort import COHORT

HERE = Path(__file__).resolve().parent
SITE = ROOT / "docs"
METERS = ["input_tokens", "output_tokens", "cached_tokens", "ms"]


def lines(items):
    return "".join(dump(it) + "\n" for it in items)


def extract(db, model):
    with closing(sqlite3.connect(f"file:{db}?mode=ro", uri=True)) as conn:
        require(
            conn.execute("SELECT coalesce(sum(amount),0) FROM charges").fetchone()[0]
            <= MAX_COST,
            "Exceeded budget",
        )
        records = conn.execute(
            """SELECT pin,task,step,payload,data FROM charges
            WHERE model=? AND phase='done' ORDER BY task,step""",
            (model,),
        ).fetchall()
    return [
        dict(protocol=p, id=c, step=i, request_sha256=h, **json.loads(d))
        for p, c, i, h, d in records
    ]


def replay(model, cases, records):
    data = {(r["id"], r["step"]): r for r in records}
    require(len(data) == len(records), "Duplicate turn")
    rows = []
    texts = {}
    pin = protocol_id()
    for c in cases:
        key = c["id"]
        answers = texts[key] = []
        meters = dict.fromkeys(METERS, 0)
        truncated = 0
        while True:
            row, store = simulate(c, answers)
            if row is not None:
                break
            r = data.pop((key, len(answers)), None)
            require(r is not None, "Incomplete journal for " + model + " / " + key)
            require(
                set(r)
                == set(METERS)
                | {
                    "id",
                    "step",
                    "protocol",
                    "served",
                    "request_sha256",
                    "visible",
                    "utc",
                },
                "Unexpected journal fields",
            )
            require(r["protocol"] == pin, "Protocol mismatch")
            identity(model, r["served"])
            require(
                r["request_sha256"]
                == sha(request_bytes(model, c["task"], store.events)),
                "Wrong prompt",
            )
            for field in METERS:
                meters[field] += counter(r[field])
            require(
                0 < r["input_tokens"]
                and r["cached_tokens"] <= r["input_tokens"]
                and r["output_tokens"] <= LIMIT
                and r["ms"] > 0,
                "Bad usage",
            )
            require(
                set(r["visible"]) == {"limited", "calls", "text"}, "Unexpected content"
            )
            answers.append(normalize(r["visible"]))
            truncated += int(r["visible"]["limited"])
        cost = RATES[model].price(meters["input_tokens"], meters["output_tokens"])
        row.update(
            model=model,
            served=r["served"],
            provider=RATES[model].provider,
            version=VERSION,
            goal=c["expected"][0],
            expected=c["expected"][1:],
            requests=len(answers),
            truncated=truncated,
            **meters,
            list_usd=cost / USD,
        )
        rows.append(row)
    require(not data, "Unused turns")
    require(len({r["served"] for r in records}) == 1, "Model version changed mid-run")
    return rows, texts


def statistics(model, panel, rows):
    s = summarize(rows)
    meter = {k: sum(row[k] for row in rows) for k in METERS + ["truncated", "requests"]}
    cost = RATES[model].price(meter["input_tokens"], meter["output_tokens"])
    time = sorted(row["ms"] for row in rows)
    return dict(
        model=model,
        panel=panel,
        **s,
        **meter,
        list_usd=cost / USD,
        usd_per_pass=round(cost / USD / s["strict"], 8) if s["strict"] else None,
        p50_ms=median(time),
        p95_ms=time[ceil(0.95 * len(time)) - 1],
    )


def build(journals, grader=verify):
    cases = load()
    require(len(cases) == 150 and len({c["id"] for c in cases}) == 150, "Bad suite")
    rows = []
    metrics = []
    for model, records in journals.items():
        trials, answers = replay(model, cases, records)
        passes = grader(cases, answers, trials)
        require(passes == sum(r["strict"] for r in trials), "Incorrect strict count")
        rows.extend(trials)
        for panel in ["all", "paired", "new", "easy", "medium", "hard"]:
            group = [
                r
                for r in trials
                if panel == "all"
                or r["panel"] == panel
                or (r["panel"] == "new" and r["level"] == panel)
            ]
            metrics.append(statistics(model, panel, group))
        print(model, passes, "/ 150", metrics[-6]["list_usd"], "USD at list rates")
    require(
        len(rows) == 150 * len(COHORT) and set(journals) == set(COHORT),
        "Incomplete release cohort",
    )
    require(
        sum(m["list_usd"] for m in metrics if m["panel"] == "all") <= 15,
        "Budget exceeded",
    )
    return rows, metrics


def artifacts(journals, rows, metrics):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(metrics[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(metrics)
    for m, records in journals.items():
        yield HERE / "evidence" / (m + ".jsonl"), lines(records)
    for folder, suffix in [(HERE, ""), (SITE, "-0.2.1")]:
        yield folder / ("results" + suffix + ".jsonl"), lines(rows)
        yield folder / ("metrics" + suffix + ".csv"), out.getvalue()
    yield (
        SITE / "cloud-data.js",
        "window.cloudCohort = "
        + dump(COHORT)
        + ";\nwindow.cloudTrials = "
        + dump(rows)
        + ";\n",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--from-ledger",
        action="store_true",
        help="Prepare full publication after a live run",
    )
    parser.add_argument(
        "--single", choices=RATES, help="Check one journal without publication"
    )
    opts = parser.parse_args()
    journals = {}
    for m in [opts.single] if opts.single else COHORT:
        if opts.from_ledger:
            journals[m] = extract(DB, m)
        else:
            journals[m] = [
                json.loads(line)
                for line in (HERE / "evidence" / (m + ".jsonl"))
                .read_text()
                .splitlines()
            ]
    if opts.single:
        cases = load()
        rows, answers = replay(opts.single, cases, journals[opts.single])
        print(opts.single, verify(cases, answers, rows), "/ 150")
        return
    rows, metrics = build(journals)
    for path, body in artifacts(journals, rows, metrics):
        if opts.from_ledger:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(body.encode())
        else:
            require(path.read_bytes() == body.encode(), "Stale " + str(path))


if __name__ == "__main__":
    main()
