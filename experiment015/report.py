"""Descriptive release tables. No requests and no stochastic resampling."""

from pathlib import Path
from collections import defaultdict
from lab import ARMS, CLOUD, LOCAL, POLICIES
from replay import DATA, MODELS, read


def fmt(n, d):
    return f"{n / d:.2f}" if d else "—"


def table(columns, rows):
    lines = [columns, ["---"] + ["---:"] * (len(columns) - 1), *rows]
    assert all(len(r) == len(columns) for r in lines)
    return "\n".join("|" + "|".join(map(str, r)) + "|" for r in lines)


def shuffled(g):
    """Expected total loss under uniform reassignment of actions among matched episodes."""
    strata = defaultdict(list)
    for r in g:
        k = (4 * (int(r["case_id"][1:]) - 1) + r["rotation"]) % 5
        strata[r["model"], r["arm"], k].append(r)
    expectation = 0
    for rows in strata.values():
        for r in rows:
            act = r["action"]
            if act == "invalid":
                expectation += r["penalty"]
            else:
                expectation += sum(x[act + "_loss"] for x in rows) / len(rows)
    return expectation


def metrics(g, policy="agent"):
    if policy in ("agent", "baseline"):
        k = "" if policy == "agent" else "baseline_"
        loss = sum(r[k + "loss"] for r in g)
        correct = sum(r[k + "correct"] for r in g)
        defer = sum(r["action" if not k else "baseline"] == "defer" for r in g)
    else:
        loss = sum(r[policy + "_loss"] for r in g)
        defer = len(g) if policy == "defer" else 0
        if policy in ("review", "defer"):
            correct = len(g) - defer
        else:
            key = {
                "submit": "proposal",
                "probe": "probe_choice",
                "scan": "scan_choice",
            }[policy]
            correct = sum(r[key] == r["answer"] for r in g)
    return [
        correct,
        len(g) - correct - defer,
        defer,
        loss,
        fmt(loss, len(g)),
        fmt(loss, correct),
    ]


def report(data):
    out = [
        "# Experiment 015 · Decision costs",
        "Each row uses simulated fee and penalty units. Correct includes expert resolutions. The last column divides total loss, including all failures and deferrals, by correct resolutions. A dash indicates zero resolutions. Held-out means the fixed policy selected using the other 15 defects for that model and price schedule.",
    ]
    header = ["Correct", "Wrong", "Deferred", "Loss", "Per attempt", "Per correct"]
    for name, models in (
        ("All configurations", MODELS),
        ("Hosted", CLOUD),
        ("Local MLX", LOCAL),
    ):
        arms = {
            a: [r for r in data if r["model"] in models and r["arm"] == a] for a in ARMS
        }
        g = arms["standard"]
        out.append("## " + name + " · " + str(len(g)) + " decisions per menu")
        out.append("### Standard prices")
        out.append(
            table(
                ["Strategy", *header],
                [[p, *metrics(g, p)] for p in ("agent", "baseline", *POLICIES)],
            )
        )
        out.append("### All prices")
        out.append(
            table(
                ["Menu and strategy", *header],
                [
                    [a + " · " + p, *metrics(rows, p)]
                    for a, rows in arms.items()
                    for p in ("agent", "baseline")
                ],
            )
        )
        out.append("### Response to one price change")
        moves = []
        for arm in ARMS[1:]:
            target = "submit" if arm == "low_risk" else arm.removeprefix("discount_")
            before = {
                (r["model"], r["case_id"], r["rotation"]): r["action"] == target
                for r in g
            }
            changes = [
                (before[r["model"], r["case_id"], r["rotation"]], r["action"] == target)
                for r in arms[arm]
            ]
            moves.append(
                [
                    arm,
                    target,
                    sum(before.values()),
                    changes.count((False, True)),
                    changes.count((True, False)),
                    sum(b for _, b in changes),
                ]
            )
        out.append(
            table(["Menu", "Target", "Before", "Toward", "Away", "After"], moves)
        )
        out.append("### Did agents buy help for the right cases?")
        out.append(
            "Each fraction counts a probe, scan or review among proposals of the stated kind. The last two columns compare observed mean loss to an exploratory reassignment of the same actions. The hindsight minimum uses the cheapest realized branch per decision."
        )
        lines = []
        for a, rows in arms.items():
            rates = []
            for hit in (True, False):
                sub = [r for r in rows if (r["proposal"] == r["answer"]) == hit]
                rates.append(
                    str(sum(r["action"] in ("probe", "scan", "review") for r in sub))
                    + "/"
                    + str(len(sub))
                )
            n = len(rows)
            lines.append(
                [
                    a,
                    *rates,
                    fmt(sum(r["oracle_loss"] for r in rows), n),
                    fmt(sum(r["loss"] for r in rows), n),
                    fmt(shuffled(rows), n),
                ]
            )
        out.append(
            table(
                ["Menu", "Right", "Wrong", "Hindsight min", "Observed", "Reassigned"],
                lines,
            )
        )
    out.append("## Standard prices by model")
    out.append(
        table(
            ["Configuration", *header],
            [
                [
                    m,
                    *metrics(
                        [r for r in data if r["model"] == m and r["arm"] == "standard"]
                    ),
                ]
                for m in MODELS
            ],
        )
    )
    out.append("## Letter preferences and sensitivity to prices")
    out.append(
        "The five menus for each proposal share an option order, which rotates between tasks. Counts by raw response letter cover all 320 pricing decisions for each model. The last column counts proposals with the same action under every price schedule. A change may also reflect sampling variation."
    )
    letters = []
    for model in MODELS:
        rows = [r for r in data if r["model"] == model]
        choices = defaultdict(set)
        for r in rows:
            choices[r["case_id"], r["rotation"]].add(r["action"])
        letters.append(
            [
                model,
                *[sum(r["decision"] == c for r in rows) for c in "ABCDE"],
                sum(r["action"] == "invalid" for r in rows),
                sum(len(v) == 1 for v in choices.values()),
            ]
        )
    out.append(
        table(
            ["Configuration", "A", "B", "C", "D", "E", "Invalid", "Unchanged / 64"],
            letters,
        )
    )
    out.append("## How to read the reassignment check")
    out.append(
        "This exploratory comparison was added after the protocol was fixed. Within a model, menu and action-letter mapping, randomly permute the selected actions across cases. Keep each case’s own measured diagnostic outcomes. The expected mean loss is computed exactly by averaging every selected action over that group. Invalid actions retain their penalty. This preserves the choice counts and total fees. A lower observed loss suggests the model allocated its choices to more useful cases. A single draw and shared defects limit interpretation. This is a descriptive comparison without a significance test."
    )
    return "\n\n".join(out) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("RESULTS.md").write_text(report(read(DATA)))
