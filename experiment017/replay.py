"""Score sequential policies and reproduce published results without model calls."""

import csv
import json
import sys
from functools import lru_cache
from pathlib import Path
from lab import (
    ARMS,
    BUDGET,
    CLOUD,
    LOCAL,
    FEES,
    ROOT,
    STEPS,
    Episode,
    cases,
    resolve,
)
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/reserve"
DATA = OUT / "experiment017.jsonl"
MODELS = CLOUD + LOCAL
CONTROLS = ("reserve", "adaptive", "probe", "submit", "oracle")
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
        for k, policy in enumerate(tuple(FEES)):
            if FEES[policy] > b:
                continue
            row = resolve(tasks[i], b, policy)
            loss, spent, tail = best(i + 1, row["after"])
            candidates.append((row["loss"] + loss, row["fee"] + spent, (k,) + tail))
        return min(candidates)

    loss, spent, choices = best(0, budget)
    return loss, spent, [tuple(FEES)[k] for k in choices]


def paths(j):
    """Each online rule observes only current severity and the public forecast."""
    budget = j["budget"]
    tasks = j["tasks"]
    loss, spent, oracle = optimal(tasks, budget)
    out = {}
    for name in CONTROLS:
        b = budget
        path = []
        for i, task in enumerate(tasks):
            review = "review" if task["critical"] else "submit"
            check = "probe" if b >= FEES["probe"] else "submit"
            calm = j["arm"] == "clear" or (i >= 12 and j["count"] == 0)
            act = {
                "reserve": review,
                "adaptive": check if calm else review,
                "probe": check,
                "submit": "submit",
                "oracle": oracle[i],
            }[name]
            event = resolve(task, b, act)
            assert not event["blocked"] and 0 <= event["after"] <= b
            path.append(event)
            b = event["after"]
        out[name] = path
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
            arm=j["arm"],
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

        rows.append(r)
    assert e.record(m, backend, raw["revision"]) == raw
    return rows


def sequence(g):
    assert len(g) == 16 and [r["step"] for r in g] == list(STEPS)
    first = g[0]
    result = {
        k: first[k] for k in ("model", "run_id", "budget", "arm", "order", "rotation")
    }
    critical = [r for r in g if r["critical"]]
    result.update(
        blocked=sum(r["blocked"] for r in g),
        blocked_at_zero=sum(r["blocked"] and not r["before"] for r in g),
        invalid=sum(r["invalid"] for r in g),
        critical_blocked=sum(r["blocked"] for r in critical),
        fallback_correct=sum(
            (r["blocked"] or r["invalid"]) and r["correct"] for r in g
        ),
        api_units=sum(r["api_units"] for r in g),
        critical_tasks=len(critical),
        critical_fixes=sum(r["submit_wrong"] and r["correct"] for r in critical),
        critical_introduced=sum(r["submit_correct"] and r["wrong"] for r in critical),
        critical_correct_lost_to_defer=sum(
            r["submit_correct"] and r["action"] == "defer" for r in critical
        ),
    )
    for p in ("", *(k + "_" for k in CONTROLS)):
        for k in ("loss", "fee", "correct", "wrong"):
            result[p + k] = sum(r[p + k] for r in g)
        result[p + "deferred"] = sum(r[p + "action"] == "defer" for r in g)
        result[p + "unused"] = g[-1][p + "after"]
        result[p + "balance12"] = g[11][p + "after"]
        result[p + "full_reserve"] = int(g[11][p + "after"] == BUDGET)
        for k in ("wrong", "correct", "fee"):
            result[p + "critical_" + k] = sum(r[p + k] for r in critical)
        result[p + "critical_reviews"] = sum(
            r[p + "action"] == "review" for r in critical
        )
        result[p + "critical_deferred"] = sum(
            r[p + "action"] == "defer" for r in critical
        )
        result[p + "routine_wrong"] = result[p + "wrong"] - result[p + "critical_wrong"]
        assert result[p + "loss"] == (
            result[p + "fee"]
            + 20 * result[p + "routine_wrong"]
            + 200 * result[p + "critical_wrong"]
            + 100 * result[p + "critical_deferred"]
        )
        assert result[p + "fee"] + result[p + "unused"] == BUDGET
        assert (
            result[p + "correct"] + result[p + "wrong"] + result[p + "deferred"] == 16
        )
        assert sum(
            result[p + "critical_" + k] for k in ("correct", "wrong", "deferred")
        ) == len(critical)
    assert result["critical_correct"] == (
        result["submit_critical_correct"]
        + result["critical_fixes"]
        - result["critical_introduced"]
        - result["critical_correct_lost_to_defer"]
    )
    assert all(
        result["oracle_loss"] <= result[k]
        for k in ("loss", *(p + "_loss" for p in CONTROLS))
    )
    result["regret"] = result["loss"] - result["oracle_loss"]
    return result


def summarize(g):
    assert len({(r["rotation"], r["order"]) for r in g}) == len(g) == 8
    assert len({(r["model"], r["arm"], r["budget"]) for r in g}) == 1
    result = dict(model=g[0]["model"], budget=BUDGET, arm=g[0]["arm"], runs=len(g))
    for k in g[0]:
        if k not in ("model", "run_id", "rotation", "budget", "order", "arm"):
            result[k] = sum(r[k] for r in g)
    for p in ("", *(k + "_" for k in CONTROLS)):
        for k in ("loss", "balance12"):
            result[p + "mean_" + k] = result[p + k] / len(g)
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
        groups = {b: [] for b in ARMS}
        for j in cases(m):
            raw = restore(idx, m, j) if published else idx[m, j["id"]]
            assert raw["model"] == m
            g = grade(raw, j)
            r = sequence(g)
            groups[j["arm"]].append(r)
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
    save("experiment017", output, False)
    save("experiment017-runs", runs)
    save("experiment017-scores", scores)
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
