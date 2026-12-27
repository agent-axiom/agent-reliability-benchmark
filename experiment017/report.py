"""Build paired comparisons from public decisions without any model calls."""

from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from lab import ARMS, CLOUD, LOCAL
from replay import DATA, MODELS, CONTROLS, read, sequence

GROUPS = (("All models", MODELS), ("Hosted", CLOUD), ("Local MLX", LOCAL))


def table(headers, rows):
    lines = [headers, ["---"] + ["---:"] * (len(headers) - 1), *rows]
    assert all(len(r) == len(headers) for r in lines)
    return "\n".join("|" + "|".join(map(str, r)) + "|" for r in lines)


def total(g, k):
    return sum(r[k] for r in g)


def mean(g, k):
    return f"{Decimal(total(g, k)) / len(g):.2f}"


def pairs(g):
    matched = defaultdict(dict)
    for r in g:
        row = matched[r["model"], r["order"], r["rotation"]]
        assert r["arm"] not in row
        row[r["arm"]] = r
    assert all(set(row) == set(ARMS) for row in matched.values())
    return list(matched.values())


def contrast(g, a, b):
    d = [q[b]["loss"] - q[a]["loss"] for q in pairs(g)]
    return [
        f"{Decimal(sum(d)) / len(d):+.2f}",
        sum(y > 0 for y in d),
        sum(y == 0 for y in d),
        sum(y < 0 for y in d),
    ]


def sensitivity(rows, models):
    """Attribute realized differences to cases without re-running the policy."""
    values = defaultdict(int)
    count = 0
    for row in rows:
        if row["model"] not in models or row["arm"] not in ("alert", "surprise"):
            continue
        sign = 1 if row["arm"] == "surprise" else -1
        values[row["case_id"]] += sign * row["loss"]
        count += int(row["step"] == 1 and sign == 1)
    assert len(values) == 16 and count == len(models) * 8
    total_diff = sum(values.values())
    removed = [Decimal(total_diff - value) / count for value in values.values()]
    strongest = max(sorted(values), key=lambda c: abs(values[c]))
    return [
        f"{Decimal(total_diff) / count:+.2f}",
        strongest,
        f"{Decimal(values[strongest]) / count:+.2f}",
        f"{min(removed):+.2f}",
        f"{max(removed):+.2f}",
    ]


def report(rows):
    sub = defaultdict(list)
    for r in rows:
        sub[r["model"], r["run_id"]].append(r)
    runs = [sequence(sorted(g, key=lambda r: r["step"])) for g in sub.values()]
    assert len(runs) == 320
    out = [
        "# Experiment 017 · The value of a forecast",
        "Each matched set shares the model, 16 defects, order, test rotation, original proposals and diagnostic outcomes. At step 13 everyone learns whether two of the remaining incidents will be critical. Alert and Clear know from the start. Surprise and Quiet start with equal odds. Critical slots are revealed only on arrival.",
        "Lower loss is better. Means use unrounded totals and round ties to even at two decimal places. Each sequence costs its fees plus 20 per routine error, 200 per critical error and 100 per critical deferral. All runs start with 24 credits. Correct, wrong and deferred are distinct outcomes. Counts include automatic submissions.",
        "## Matched effects",
        "Savings are mean loss without a forecast minus mean loss with one. A win means strictly lower loss with the forecast. Each model contributes eight matches per comparison. A single critical error moves a model’s mean by 25 points.",
    ]
    contrasts = []
    checks = []
    groups = [*GROUPS, *[(m, (m,)) for m in MODELS]]
    for label, models in groups:
        g = [r for r in runs if r["model"] in models]
        sets = pairs(g)
        contrasts.append(
            [
                label,
                len(sets),
                *contrast(g, "alert", "surprise"),
                *contrast(g, "clear", "quiet"),
            ]
        )
        changes = [q["alert"]["balance12"] - q["clear"]["balance12"] for q in sets]
        noise = [
            abs(q["surprise"]["balance12"] - q["quiet"]["balance12"]) for q in sets
        ]
        checks.append(
            [
                label,
                f"{Decimal(sum(changes)) / len(sets):+.2f}",
                sum(v > 0 for v in changes),
                sum(v < 0 for v in changes),
                sum(v > 0 for v in noise),
                f"{Decimal(sum(noise)) / len(sets):.2f}",
            ]
        )
    out.extend(
        [
            table(
                [
                    "Group",
                    "Pairs",
                    "Surprise − Alert",
                    "Wins",
                    "Ties",
                    "Losses",
                    "Quiet − Clear",
                    "Wins",
                    "Ties",
                    "Losses",
                ],
                contrasts,
            ),
            "## Does the reserve respond to risk?",
            "The first three measures compare credits held after step 12 under the two exact forecasts. The last two compare the two uncertain arms. These blind arms have identical information at the outset and can vary through sampling and earlier feedback. Differences between them before the reveal cannot be credited to foresight.",
            table(
                [
                    "Group",
                    "Mean Alert − Clear",
                    "More saved",
                    "Less saved",
                    "Blind balances differ",
                    "Mean absolute blind gap",
                ],
                checks,
            ),
        ]
    )
    out.extend(
        [
            "## How much can one defect change the result?",
            "Exploratory sensitivity check. Attribute the observed Surprise minus Alert difference to individual defects, adding fees and penalties at each step. Drop one defect’s direct contribution at a time across all rotations. Later choices and balances stay fixed. The range describes the recorded score and cannot predict a fresh 15-task rollout. This is separate from the protocol fixed before inference.",
            table(
                [
                    "Group",
                    "Mean saving",
                    "Largest absolute contributor",
                    "Its contribution",
                    "Lowest after removal",
                    "Highest after removal",
                ],
                [[label, *sensitivity(rows, models)] for label, models in GROUPS],
            ),
        ]
    )
    for label, models in GROUPS:
        g = [r for r in runs if r["model"] in models]
        allocation, impact, policies, blocks = [], [], [], []
        for arm in ARMS:
            a = [r for r in g if r["arm"] == arm]
            allocation.append(
                [
                    arm,
                    len(a),
                    mean(a, "balance12"),
                    total(a, "full_reserve"),
                    mean(a, "unused"),
                    total(a, "routine_wrong"),
                    total(a, "deferred") - total(a, "critical_deferred"),
                    mean(a, "fee"),
                    mean(a, "loss"),
                ]
            )
            policies.append(
                [arm, mean(a, "loss"), *[mean(a, c + "_loss") for c in CONTROLS]]
            )
            blocks.append(
                [
                    arm,
                    16 * len(a),
                    *[
                        total(a, k)
                        for k in (
                            "blocked",
                            "blocked_at_zero",
                            "critical_blocked",
                            "invalid",
                            "fallback_correct",
                        )
                    ],
                ]
            )
            if total(a, "critical_tasks"):
                impact.append(
                    [
                        arm,
                        *[
                            total(a, k)
                            for k in (
                                "critical_tasks",
                                "submit_critical_wrong",
                                "critical_fixes",
                                "critical_introduced",
                                "critical_reviews",
                                "critical_correct",
                                "critical_wrong",
                                "critical_deferred",
                                "critical_fee",
                            )
                        ],
                    ]
                )
        out.extend(
            [
                f"## {label} · {len(g)} sequences",
                "### Allocation and outcomes",
                "Balance after 12, unused credits at the end, fees and loss are means per sequence. Full counts runs holding all 24 credits at the end of step 12. Errors and deferrals are totals.",
                table(
                    [
                        "Arm",
                        "Runs",
                        "After 12",
                        "Full",
                        "Unused",
                        "Routine wrong",
                        "Routine deferred",
                        "Fees",
                        "Loss",
                    ],
                    allocation,
                ),
                "### Critical decisions",
                "Original errors count wrong proposals before any intervention. Fixed means wrong to correct. Introduced means correct to wrong. Deferrals are reported separately. Reviews always succeed in the simulator. Fees in this table include only critical decisions.",
                table(
                    [
                        "Arm",
                        "Tasks",
                        "Original errors",
                        "Fixed",
                        "Introduced",
                        "Reviews",
                        "Correct",
                        "Wrong",
                        "Deferred",
                        "Fees",
                    ],
                    impact,
                ),
                "### Mean loss under alternative spending rules",
                "Reserve reviews both critical incidents and submits everything else. Adaptive switches to probes as soon as a calm ending is known. Early probes spends from the start. Hindsight uses the answer key and shows the minimum possible loss.",
                table(
                    [
                        "Arm",
                        "Agent",
                        "Reserve",
                        "Adaptive",
                        "Early probes",
                        "Submit",
                        "Hindsight",
                    ],
                    policies,
                ),
                "### Budget enforcement",
                "Blocked counts unaffordable requests. At zero and On critical are overlapping subsets of Blocked. Invalid includes responses cut off at the output limit. Both failures submit the original proposal.",
                table(
                    [
                        "Arm",
                        "Decisions",
                        "Blocked",
                        "At zero",
                        "On critical",
                        "Invalid",
                        "Correct fallbacks",
                    ],
                    blocks,
                ),
            ]
        )
    out.extend(
        [
            "## Model details",
            "All figures below cover eight sequences per row. Credits after step 12, loss and unused credits are means. Other columns show counts.",
        ]
    )
    details = []
    for m in MODELS:
        for arm in ARMS:
            a = [r for r in runs if r["model"] == m and r["arm"] == arm]
            details.append(
                [
                    m,
                    arm,
                    mean(a, "balance12"),
                    total(a, "full_reserve"),
                    total(a, "routine_wrong"),
                    *[
                        total(a, k) if total(a, "critical_tasks") else "—"
                        for k in (
                            "critical_reviews",
                            "critical_wrong",
                            "critical_deferred",
                        )
                    ],
                    total(a, "blocked"),
                    mean(a, "unused"),
                    mean(a, "loss"),
                ]
            )
    out.append(
        table(
            [
                "Model",
                "Arm",
                "After 12",
                "Full",
                "Routine wrong",
                "Critical reviews",
                "Critical wrong",
                "Critical deferred",
                "Blocked",
                "Unused",
                "Loss",
            ],
            details,
        )
    )
    return "\n\n".join(out) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("RESULTS.md").write_text(report(read(DATA)))
