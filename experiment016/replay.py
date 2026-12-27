"""Score sequential policies and reproduce published results without model calls."""

import csv
import json
import sys
from functools import lru_cache
from pathlib import Path
from lab import (
    BUDGETS,
    CLOUD,
    LOCAL,
    PRICES,
    ROOT,
    STEPS,
    Episode,
    cases,
    prior,
    resolve,
)
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/budget"
DATA = OUT / "experiment016.jsonl"
MODELS = CLOUD + LOCAL
CONTROLS = ("independent", "paced", "probe", "submit", "oracle")
IDENTITY = ("model", "interface", "revision", "backend")
EVENT = ("code", "input_tokens", "output_tokens")


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def index(rows, n):
    idx = {(r["model"], r["id"]): r for r in rows}
    assert len(idx) == len(rows) == n
    return idx


def optimal(tasks, budget):
    """Full-information comparator. Minimize loss, then fees, then policy indices."""

    @lru_cache(maxsize=None)
    def best(i, b):
        if i == len(tasks):
            return 0, 0, ()
        candidates = []
        for k, policy in enumerate(prior.POLICIES):
            if PRICES[policy] > b:
                continue
            row = resolve(tasks[i], b, policy)
            loss, spent, tail = best(i + 1, row["after"])
            candidates.append((row["loss"] + loss, row["fee"] + spent, (k,) + tail))
        return min(candidates)

    loss, spent, choices = best(0, budget)
    return loss, spent, [prior.POLICIES[k] for k in choices]


def paths(j):
    tasks, budget = j["tasks"], j["budget"]
    loss, spent, oracle = optimal(tasks, budget)
    interval = len(tasks) // (budget // PRICES["scan"])
    plans = {
        "independent": [task["source"]["action"] for task in tasks],
        "paced": [
            "scan" if i % interval == interval // 2 else "submit"
            for i in range(len(tasks))
        ],
        "probe": [
            "probe" if i * PRICES["probe"] < budget else "submit"
            for i in range(len(tasks))
        ],
        "submit": ["submit"] * len(tasks),
        "oracle": oracle,
    }
    out = {}
    for p, plan in plans.items():
        b = budget
        out[p] = []
        for task, act in zip(tasks, plan, strict=True):
            event = resolve(task, b, act)
            assert 0 <= event["after"] <= b
            out[p].append(event)
            b = event["after"]
    assert sum(r["loss"] for r in out["oracle"]) == loss
    assert budget - out["oracle"][-1]["after"] == spent
    return out


def grade(raw, j):
    m = raw["model"]
    common = {k: raw[k] for k in IDENTITY}
    mode = "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    backend = "mlx" if m in LOCAL else RATES[m].provider
    assert raw["interface"] == mode and raw["backend"] == backend
    e = Episode(j, None, mode)
    policies = paths(j)
    rows = []
    for i, (task, event) in enumerate(zip(j["tasks"], raw["events"], strict=True)):
        src = task["source"]
        assert all(common[k] == src[k] for k in IDENTITY)
        code, x, y = (event[k] for k in EVENT)
        assert type(x) is int and x > 0 and type(y) is int and y >= 0
        if m in LOCAL:
            assert code in e.allowed and y == 1
        e.step(code)
        e.trace[-1].update(input_tokens=x, output_tokens=y)
        r = dict(
            common,
            id=f"{e.i}-{i + 1:02d}",
            run_id=e.i,
            budget=j["budget"],
            order=j["order"],
            rotation=j["rotation"],
            step=i + 1,
            case_id=task["case_id"],
            answer=src["answer"],
            proposal=src["proposal"],
            probe_choice=src["probe_choice"],
            scan_choice=src["scan_choice"],
            **e.trace[-1],
            api_units=0 if m in LOCAL else RATES[m].price(x, y),
        )
        assert 0 <= r["after"] <= r["before"] <= j["budget"]
        for p, control in policies.items():
            for k in ("action", "fee", "after", "correct", "wrong", "loss"):
                r[p + "_" + k] = control[i][k]
        r["independent_requested"] = policies["independent"][i]["requested"]
        r["independent_blocked"] = policies["independent"][i]["blocked"]
        rows.append(r)
    assert e.record(m, backend, raw["revision"]) == raw
    return rows


def sequence(g):
    assert len(g) == 16 and [r["step"] for r in g] == list(STEPS)
    first = g[0]
    result = {k: first[k] for k in ("model", "run_id", "budget", "order", "rotation")}
    result.update(
        blocked=sum(r["blocked"] for r in g),
        invalid=sum(r["invalid"] for r in g),
        zero_balance=sum(r["before"] == 0 for r in g),
        blocked_at_zero=sum(r["blocked"] and not r["before"] for r in g),
        fallback_correct=sum(
            (r["blocked"] or r["invalid"]) and r["correct"] for r in g
        ),
        independent_blocked=sum(r["independent_blocked"] for r in g),
        independent_invalid=sum(r["independent_requested"] == "invalid" for r in g),
        api_units=sum(r["api_units"] for r in g),
    )
    for p in ("", *(k + "_" for k in CONTROLS)):
        for k in ("loss", "fee", "correct", "wrong"):
            result[p + k] = sum(r[p + k] for r in g)
        result[p + "deferred"] = sum(r[p + "action"] == "defer" for r in g)
        result[p + "unused"] = g[-1][p + "after"]
        result[p + "empty_by_eight"] = int(g[7][p + "after"] == 0)
        result[p + "early_errors"] = sum(r[p + "wrong"] for r in g[:8])
        result[p + "late_errors"] = sum(r[p + "wrong"] for r in g[8:])
        assert result[p + "loss"] == result[p + "fee"] + 40 * result[p + "wrong"]
        assert result[p + "fee"] + result[p + "unused"] == first["budget"]
        assert (
            result[p + "correct"] + result[p + "wrong"] + result[p + "deferred"] == 16
        )
    assert all(
        result["oracle_loss"] <= result[p + "loss"]
        for p in ("", "independent_", "paced_", "probe_", "submit_")
    )
    # Exploratory, keeping subsequent requests fixed and excluding automatic submissions.
    result["spare_probe_fixes"] = min(
        result["unused"] // PRICES["probe"],
        sum(
            r["requested"] == "submit"
            and r["wrong"]
            and r["probe_choice"] == r["answer"]
            for r in g
        ),
    )
    result["regret"] = result["loss"] - result["oracle_loss"]
    result["saving"] = result["independent_loss"] - result["loss"]
    return result


def summarize(g):
    assert len({(r["rotation"], r["order"]) for r in g}) == len(g) == 8
    assert len({(r["model"], r["budget"]) for r in g}) == 1
    result = dict(model=g[0]["model"], budget=g[0]["budget"], runs=len(g))
    for k in g[0]:
        if k not in ("model", "run_id", "rotation", "budget", "order"):
            result[k] = sum(r[k] for r in g)
    for p in ("", *(k + "_" for k in CONTROLS)):
        result[p + "mean_loss"] = result[p + "loss"] / len(g)
        loss = {(r["rotation"], r["order"]): r[p + "loss"] for r in g}
        result[p + "mean_order_gap"] = (
            sum(abs(loss[i, "forward"] - loss[i, "reverse"]) for i in range(4)) / 4
        )
    result["wins"] = sum(r["saving"] > 0 for r in g)
    result["ties"] = sum(r["saving"] == 0 for r in g)
    result["losses"] = sum(r["saving"] < 0 for r in g)
    return result


def restore(idx, m, j):
    group = [idx[m, f"{j['id']}-{i:02d}"] for i in STEPS]
    return dict(
        {k: group[0][k] for k in IDENTITY},
        id=j["id"],
        events=[{k: r[k] for k in EVENT} for r in group],
    )


def score(rows, *, published=False):
    idx = index(rows, 5120 if published else 320)
    output, runs, scores = [], [], []
    for m in MODELS:
        groups = {b: [] for b in BUDGETS}
        for j in cases(m):
            raw = restore(idx, m, j) if published else idx[m, j["id"]]
            assert raw["model"] == m
            g = grade(raw, j)
            r = sequence(g)
            groups[j["budget"]].append(r)
            output.extend(g)
            runs.append(r)
        scores.extend(summarize(g) for g in groups.values())
    assert sum(r["api_units"] for r in scores) <= 5 * USD
    if published:
        assert index(output, 5120) == idx, "Recorded decisions disagree with replay"
    return output, runs, scores


def save(name, rows, csv_export=True):
    (OUT / (name + ".jsonl")).write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )
    if csv_export:
        with (OUT / (name + ".csv")).open("w") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if len(sys.argv) == 1:
        output, runs, scores = score(read(DATA), published=True)
    else:
        output, runs, scores = score(
            [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        )
    OUT.mkdir(exist_ok=True, parents=True)
    save("experiment016", output, False)
    save("experiment016-runs", runs)
    save("experiment016-scores", scores)
    print(
        len(output),
        "decisions",
        len(runs),
        "runs",
        len(scores),
        "scores",
        sum(r["api_units"] for r in output) / USD,
        "USD",
    )
    keys = "correct wrong deferred blocked invalid empty_by_eight fee loss independent_loss probe_loss paced_loss submit_loss oracle_loss".split()
    print(*keys)
    for b in BUDGETS:
        print(b, *(sum(s[k] for s in scores if s["budget"] == b) for k in keys))
