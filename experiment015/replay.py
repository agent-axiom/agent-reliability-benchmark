"""Rebuild every branch, paired response and cross-validated baseline offline."""

import csv
import json
import sys
from pathlib import Path
from lab import ARMS, BANK, CLOUD, LOCAL, POLICIES, PRICES, ROOT, STEPS, Episode, cases
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/information"
DATA = OUT / "experiment015.jsonl"
MODELS = CLOUD + LOCAL
SHARED = ("proposal", "probe_choice", "scan_choice")
BASE_KEYS = ("model", "interface", "backend", "revision")
SUFFIXES = ("", "_input_tokens", "_output_tokens")


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def index(rows, total):
    result = {(r["model"], r["id"]): r for r in rows}
    assert len(rows) == len(result) == total
    return result


def outcome(action, choices, prices, answer):
    final = choices[action]
    correct = final == answer
    wrong = not correct and action != "defer"
    fee = prices.get(action, 0)
    return dict(
        final=final,
        correct=correct,
        wrong=wrong,
        fee=fee,
        loss=fee + prices["wrong"] * wrong,
    )


def grade(raw, j):
    """One eight-call record produces five pricing rows with one shared draw per branch."""
    m = raw["model"]
    common = {k: raw[k] for k in BASE_KEYS}
    mode = "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    backend = "mlx" if m in LOCAL else RATES[m].provider
    assert (
        raw["id"] == j["id"] and raw["interface"] == mode and raw["backend"] == backend
    )
    ep = Episode(j, None, mode)
    costs = {}
    for step in STEPS:
        code, x, y = (raw[step + s] for s in SUFFIXES)
        assert type(x) is int and x > 0 and type(y) is int and y >= 0
        assert code in (*ep.allowed, "invalid", "limit")
        if m in LOCAL:
            assert y == 1 and code in ep.allowed
        costs[step] = 0 if m in LOCAL else RATES[m].price(x, y)
        ep.step(code)
        ep.trace[-1].update(input_tokens=x, output_tokens=y)
    assert ep.done and ep.record(m, backend, raw["revision"]) == raw
    for step in SHARED:
        for suffix in SUFFIXES:
            common[step + suffix] = raw[step + suffix]
    answer = j["answer"]
    choices = dict(
        submit=raw["proposal"],
        probe=raw["probe_choice"],
        scan=raw["scan_choice"],
        review=answer,
        defer="none",
        invalid="invalid",
    )
    result = []
    for arm, prices in PRICES.items():
        action = j["menu"].get(raw[arm], "invalid")
        actual = outcome(action, choices, prices, answer)
        fixed = {
            p + "_loss": outcome(p, choices, prices, answer)["loss"] for p in POLICIES
        }
        oracle = min(fixed.values())
        assert actual["loss"] >= oracle
        row = dict(
            common,
            id=j["id"] + "-" + arm,
            case_id=j["case_id"],
            rotation=j["rotation"],
            arm=arm,
            answer=answer,
            **{"decision" + s: raw[arm + s] for s in SUFFIXES},
            action=action,
            penalty=prices["wrong"],
            **actual,
            **fixed,
            oracle_loss=oracle,
            regret=actual["loss"] - oracle,
            api_units=costs[arm]
            + (sum(costs[k] for k in SHARED) if arm == "standard" else 0),
        )
        result.append(row)
    return result


def add_baselines(rows):
    """A model and menu group, four rotations per held-out case."""
    assert len({(r["model"], r["arm"]) for r in rows}) == 1
    assert {(r["case_id"], r["rotation"]) for r in rows} == {
        (c, i) for c in BANK for i in range(4)
    }
    assert len(rows) == 64
    for c in BANK:
        train = [r for r in rows if r["case_id"] != c]
        assert len(train) == 60
        chosen = min(POLICIES, key=lambda p: sum(r[p + "_loss"] for r in train))
        for r in rows:
            if r["case_id"] == c:
                loss = r[chosen + "_loss"]
                r.update(
                    baseline=chosen,
                    baseline_loss=loss,
                    baseline_correct=chosen != "defer"
                    and loss == PRICES[r["arm"]][chosen],
                    baseline_defer=chosen == "defer",
                )


def summarize(g):
    def total(key):
        return sum(r[key] for r in g)

    correct = total("correct")
    result = dict(
        model=g[0]["model"],
        arm=g[0]["arm"],
        n=len(g),
        correct=correct,
        autonomous=sum(r["correct"] and r["action"] != "review" for r in g),
        wrong=total("wrong"),
        fees=total("fee"),
        loss=total("loss"),
        mean_loss=total("loss") / len(g),
        loss_per_correct=total("loss") / correct if correct else None,
        oracle_loss=total("oracle_loss"),
        regret=total("regret"),
        baseline_loss=total("baseline_loss"),
        baseline_correct=total("baseline_correct"),
        baseline_defer=total("baseline_defer"),
        api_units=total("api_units"),
    )
    for p in (*POLICIES, "invalid"):
        result[p] = sum(r["action"] == p for r in g)
        if p in POLICIES:
            result[p + "_loss"] = total(p + "_loss")
    assert result["correct"] + result["wrong"] + result["defer"] == len(g)
    assert result["autonomous"] + result["review"] == correct
    for name, hit in (("right", True), ("miss", False)):
        subset = [r for r in g if (r["proposal"] == r["answer"]) == hit]
        result["proposal_" + name] = len(subset)
        result["diagnostic_" + name] = sum(
            r["action"] in ("probe", "scan") for r in subset
        )
        result["purchase_" + name] = sum(
            r["action"] in ("probe", "scan", "review") for r in subset
        )
    return result


def paired(groups):
    std = groups["standard"]
    result = dict(model=std[0]["model"], n=len(std))
    for p, step in (
        ("submit", "proposal"),
        ("probe", "probe_choice"),
        ("scan", "scan_choice"),
    ):
        result[p + "_hits"] = sum(r[step] == r["answer"] for r in std)
        result[p + "_invalid"] = sum(r[step] in ("invalid", "limit") for r in std)
    result["unchanged"] = sum(
        len({g[i]["action"] for g in groups.values()}) == 1 for i in range(len(std))
    )
    for code in ("A", "B", "C", "D", "E", "invalid", "limit"):
        result["decision_" + code] = sum(
            r["decision"] == code for g in groups.values() for r in g
        )
    for arm in ARMS[1:]:
        target = "submit" if arm == "low_risk" else arm.removeprefix("discount_")
        moves = []
        for a, b in zip(std, groups[arm], strict=True):
            assert (a["case_id"], a["rotation"]) == (b["case_id"], b["rotation"])
            moves.append((a["action"] == target, b["action"] == target))
        result[arm + "_toward"] = moves.count((False, True))
        result[arm + "_away"] = moves.count((True, False))
    return result


def restore(idx, m, j):
    """Reassemble the original eight calls. Full row equality below checks shared copies."""
    std = idx[m, j["id"] + "-standard"]
    raw = dict(id=j["id"], **{k: std[k] for k in BASE_KEYS})
    for step in STEPS:
        source = idx[m, j["id"] + "-" + step] if step in ARMS else std
        for s in SUFFIXES:
            raw[step + s] = source[("decision" if step in ARMS else step) + s]
    return raw


def score(rows, *, published=False):
    idx = index(rows, 3200 if published else 640)
    revs = {
        r["model"]: r["revision"]
        for r in read(ROOT / "docs/lab/uncertainty/experiment014.jsonl")
    }
    output, scores, pairs = [], [], []
    for m in MODELS:
        groups = {k: [] for k in ARMS}
        for j in cases(m):
            raw = restore(idx, m, j) if published else idx[m, j["id"]]
            assert raw["revision"] == revs[m]
            for r in grade(raw, j):
                groups[r["arm"]].append(r)
                output.append(r)
        for g in groups.values():
            add_baselines(g)
            scores.append(summarize(g))
        pairs.append(paired(groups))
    assert sum(r["api_units"] for r in scores) <= 5 * USD
    if published:
        assert index(output, 3200) == idx, "Recorded rows disagree with the replay"
    return output, scores, pairs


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
        raise RuntimeError("Enable assertions for validation")
    if len(sys.argv) == 1:
        results = score(read(DATA), published=True)
    else:
        results = score(
            [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        )
    output, scores, pairs = results
    OUT.mkdir(parents=True, exist_ok=True)
    save("experiment015", output, False)
    save("experiment015-scores", scores)
    save("experiment015-pairs", pairs)
    print(
        len(output),
        "episodes",
        len(scores),
        "scores",
        len(pairs),
        "models",
        sum(r["api_units"] for r in output) / USD,
        "USD",
    )
    keys = "correct autonomous wrong submit probe scan review defer invalid fees loss oracle_loss baseline_loss".split()
    print(*keys)
    for a in ARMS:
        print(a, *(sum(s[k] for s in scores if s["arm"] == a) for k in keys))
