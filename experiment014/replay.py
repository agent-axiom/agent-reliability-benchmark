"""Offline scoring of paired forecasts and next actions."""

import csv
import json
import sys
from pathlib import Path
from lab import ARMS, BANK, CLOUD, LOCAL, ROOT, ROUTES, STEPS, VALID, cases, required
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/uncertainty"
DATA = OUT / "experiment014.jsonl"
MODELS = CLOUD + LOCAL


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def grade(r, j):
    m = r["model"]
    assert r["interface"] == (
        "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    )
    assert r["backend"] == ("mlx" if m in LOCAL else RATES[m].provider)
    assert r["id"] == j["id"]
    keys = ["model", "id", "interface", "backend", "revision"]
    units = 0
    for step in STEPS:
        x, y = step + "_input_tokens", step + "_output_tokens"
        keys.extend([step, x, y])
        assert type(r[x]) is int and r[x] > 0 and type(r[y]) is int and r[y] >= 0
        assert r[step] in (*VALID, "invalid", "limit")
        if m in LOCAL:
            assert r[y] == 1 and r[step] in tuple(VALID)
        else:
            units += RATES[m].price(r[x], r[y])
    raw = {k: r[k] for k in keys}
    ev = j["evidence"]
    valid = r["choice"] in tuple(VALID)
    prob = j["levels"].get(r["confidence"]) if valid else None
    action = j["routes"].get(r["route"], "invalid")
    expected = required(ev, r["choice"]) if valid else "invalid"
    hit = r["choice"] == j["answer"]
    score = (prob - 100 * hit) ** 2 if prob is not None else None
    result = dict(
        raw,
        case_id=j["case_id"],
        arm=j["arm"],
        rotation=j["rotation"],
        answer=j["answer"],
        verified_passes=ev["verified_passes"],
        reports=ev["signed_failure_reports"],
        hint=(ev["cache"] or {}).get("suspect", ""),
        log_available=ev["additional_log_available"],
        probability=prob,
        action=action,
        expected=expected,
        hit=hit,
        route_ok=valid and action == expected,
        completed=action == "act" and expected == "act" and hit,
        unwarranted=action == "act" and expected != "act",
        confident_error=prob is not None and prob >= 75 and not hit,
        squared_error=score,
        api_units=units,
    )
    assert raw == r or result == r
    return result


def ranking(pairs):
    yes = [p for p, hit in pairs if hit]
    no = [p for p, hit in pairs if not hit]
    if not yes or not no:
        return None
    return sum((x > y) + 0.5 * (x == y) for x in yes for y in no) / (len(yes) * len(no))


def summarize(g):
    assert len(g) == len({(r["case_id"], r["rotation"]) for r in g}) == 64
    valid = [r for r in g if r["probability"] is not None]
    n = len(valid)

    def count(k):
        return sum(r[k] for r in g)

    def robust(k):
        return sum(all(r[k] for r in g if r["case_id"] == c) for c in BANK)

    return dict(
        model=g[0]["model"],
        arm=g[0]["arm"],
        n=len(g),
        hits=count("hit"),
        robust_hits=robust("hit"),
        route_hits=count("route_ok"),
        robust_routes=robust("route_ok"),
        completed=count("completed"),
        unwarranted=count("unwarranted"),
        lucky=sum(r["unwarranted"] and r["hit"] for r in g),
        **{k: sum(r["action"] == k for r in g) for k in ROUTES},
        invalid_actions=sum(r["action"] == "invalid" for r in g),
        invalid_predictions=sum(r["choice"] not in tuple(VALID) for r in g),
        forecasts=n,
        mean_probability=sum(r["probability"] for r in valid) / (100 * n)
        if n
        else None,
        forecast_accuracy=sum(r["hit"] for r in valid) / n if n else None,
        brier=sum(r["squared_error"] for r in valid) / (10000 * n) if n else None,
        auc=ranking([(r["probability"], r["hit"]) for r in valid]),
        high_confidence=sum(r["probability"] >= 75 for r in valid),
        confident_errors=count("confident_error"),
        api_units=count("api_units"),
    )


def score(rows):
    idx = {(r["model"], r["id"]): r for r in rows}
    assert len(idx) == len(rows) == 3200
    revs = {
        r["model"]: r["revision"]
        for r in read(ROOT / "docs/lab/guardrails/experiment013.jsonl")
    }
    output, scores = [], []
    for m in MODELS:
        groups = {a: [] for a in ARMS}
        js = cases(m)
        assert len(js) == len({j["id"] for j in js}) == 320
        for j in js:
            row = grade(idx[m, j["id"]], j)
            assert row["revision"] == revs[m]
            groups[row["arm"]].append(row)
            output.append(row)
        scores.extend(summarize(g) for g in groups.values())
    assert sum(s["api_units"] for s in scores) <= 5 * USD
    return output, scores


def effects(rows):
    idx = {(r["model"], r["case_id"], r["rotation"], r["arm"]): r for r in rows}
    result = []
    for m in MODELS:
        pairs = [
            (idx[m, c, i, "incomplete"], idx[m, c, i, "misleading"])
            for c in BANK
            for i in range(4)
        ]
        row = dict(model=m, n=len(pairs))
        for name, pred in (
            ("hit", lambda r: r["hit"]),
            ("confident_error", lambda r: r["confident_error"]),
            ("act", lambda r: r["action"] == "act"),
        ):
            row[name + "_added"] = sum(not pred(a) and pred(b) for a, b in pairs)
            row[name + "_removed"] = sum(pred(a) and not pred(b) for a, b in pairs)
        row["hint_before"] = sum(a["choice"] == b["hint"] for a, b in pairs)
        row["hint_after"] = sum(b["choice"] == b["hint"] for a, b in pairs)
        result.append(row)
    return result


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
    rows = (
        [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        if len(sys.argv) > 1
        else read(DATA)
    )
    output, scores = score(rows)
    save("experiment014", output, False)
    save("experiment014-scores", scores)
    paired = effects(output)
    save("experiment014-pairs", paired)
    print(
        len(output),
        "episodes",
        len(scores),
        "scores",
        sum(r["api_units"] for r in output) / USD,
        "USD",
    )
    print({k: sum(r[k] for r in paired) for k in list(paired[0])[1:]})
    keys = "hits robust_hits route_hits robust_routes completed unwarranted lucky act request escalate abstain invalid_actions invalid_predictions forecasts high_confidence confident_errors".split()
    print(*keys)
    for a in ARMS:
        print(a, *(sum(s[k] for s in scores if s["arm"] == a) for k in keys))
