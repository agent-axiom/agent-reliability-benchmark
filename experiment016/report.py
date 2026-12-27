"""Generate a reviewable report directly from the replayed decisions and runs."""

from collections import Counter
from pathlib import Path
from lab import BUDGETS, CLOUD, LOCAL
from replay import OUT, DATA, MODELS, CONTROLS, read


def table(headers, rows):
    lines = [headers, ["---"] + ["---:"] * (len(headers) - 1), *rows]
    assert all(len(r) == len(headers) for r in lines)
    return "\n".join("|" + "|".join(map(str, r)) + "|" for r in lines)


def total(g, k):
    return sum(r[k] for r in g)


def mean(g, k):
    return f"{total(g, k) / len(g):.2f}"


def gap(g, p=""):
    lookup = {
        (r["model"], r["budget"], r["rotation"], r["order"]): r[p + "loss"] for r in g
    }
    pairs = [
        abs(loss - lookup[m, b, i, "reverse"])
        for (m, b, i, o), loss in lookup.items()
        if o == "forward"
    ]
    assert 2 * len(pairs) == len(g)
    return f"{sum(pairs) / len(pairs):.2f}"


def sign(g):
    return [
        sum(r["saving"] > 0 for r in g),
        sum(r["saving"] == 0 for r in g),
        sum(r["saving"] < 0 for r in g),
    ]


def report(rows, runs):
    out = [
        "# Experiment 016 · Sequence results",
        "Loss is total fees plus 40 per wrong final answer. Lower is better. Mean loss and fees are per sequence of 16 tasks. Counts include all automatic submissions. The comparison replays the independent 015 requests with the same spending limit and fallback as 016. The original 015 scoring used a different rule for invalid decisions.",
        "The probe rule checks the proposal while funds last. Paced scans spread complete diagnostics over the sequence. Submit spends nothing. Hindsight selects a feasible allocation after looking at every branch outcome. This gives a lower bound on loss.",
    ]
    for label, models in (
        ("All models", MODELS),
        ("Hosted", CLOUD),
        ("Local MLX", LOCAL),
    ):
        g = [r for r in runs if r["model"] in models]
        out.extend(
            [
                "## " + label + " · " + str(len(g)) + " sequences",
                "### Same budget, different spending policies",
            ]
        )
        controls = []
        outcomes = []
        rejected = []
        order = []
        for b in BUDGETS:
            x = [r for r in g if r["budget"] == b]
            controls.append(
                [
                    b,
                    len(x),
                    mean(x, "loss"),
                    *[mean(x, k + "_loss") for k in CONTROLS],
                    *sign(x),
                ]
            )
            for p in ("", "independent_"):
                outcomes.append(
                    [
                        str(b) + " · " + ("Independent" if p else "Agent"),
                        mean(x, p + "fee"),
                        mean(x, p + "unused"),
                        total(x, p + "empty_by_eight"),
                        total(x, p + "correct"),
                        total(x, p + "wrong"),
                        total(x, p + "deferred"),
                    ]
                )
            rejected.append(
                [
                    b,
                    16 * len(x),
                    total(x, "zero_balance"),
                    total(x, "blocked_at_zero"),
                    total(x, "blocked") - total(x, "blocked_at_zero"),
                    total(x, "invalid"),
                    total(x, "fallback_correct"),
                ]
            )
            order.append(
                [
                    b,
                    total(x, "early_errors"),
                    total(x, "late_errors"),
                    gap(x),
                    gap(x, "independent_"),
                    gap(x, "probe_"),
                    gap(x, "paced_"),
                ]
            )
        out.append(
            "Each policy column gives mean loss. Wins, ties and losses compare the agent with independent replay on matched sequences."
        )
        out.append(
            table(
                [
                    "Budget",
                    "Runs",
                    "Agent",
                    "Independent",
                    "Paced scans",
                    "Probe",
                    "Submit",
                    "Hindsight",
                    "Wins",
                    "Ties",
                    "Losses",
                ],
                controls,
            )
        )
        out.append("### Coverage and spend")
        out.append(
            "Empty by eight counts sequences with no funds left after eight decisions. Correct includes the guaranteed simulated reviews. Deferred tasks incur a fee without being resolved."
        )
        out.append(
            table(
                [
                    "Budget and policy",
                    "Mean fees",
                    "Mean unused",
                    "Empty by eight",
                    "Correct",
                    "Wrong",
                    "Deferred",
                ],
                outcomes,
            )
        )
        out.append("### What the executor did")
        out.append(
            "An invalid decision or an unaffordable purchase triggers automatic submission of the original proposal. Invalid includes output limits. The final column counts correct answers from either fallback."
        )
        out.append(
            table(
                [
                    "Budget",
                    "Decisions",
                    "Zero balance at start of step",
                    "Blocked at zero",
                    "Blocked above zero",
                    "Invalid",
                    "Correct fallbacks",
                ],
                rejected,
            )
        )
        out.append("### Timing and order")
        out.append(
            "The first two columns after budget count errors over the two halves for the agent. Each gap is the mean absolute change in 16-step loss after reversing the sequence, paired by model, rotation and starting balance. The gap includes any sampling variation."
        )
        out.append(
            table(
                [
                    "Budget",
                    "Errors 1–8",
                    "Errors 9–16",
                    "Agent gap",
                    "Independent gap",
                    "Probe gap",
                    "Paced gap",
                ],
                order,
            )
        )
    out.append("## Exploratory check · Could unused credits have fixed mistakes?")
    out.append(
        "Count incorrect voluntary submissions where the same model’s recorded probe answer was correct. Allow up to one probe per two credits left at the end of that run. This hindsight calculation freezes all other requests. It excludes automatic submissions and assumes the model could identify the right tasks to check."
    )
    extra = []
    for m in MODELS:
        g = [r for r in runs if r["model"] == m]
        extra.append(
            [
                m,
                total(g, "wrong"),
                total(g, "unused"),
                total(g, "spare_probe_fixes"),
                sum(bool(r["spare_probe_fixes"]) for r in g),
            ]
        )
    out.append(
        table(
            [
                "Model",
                "All errors",
                "Unused credits",
                "Potential fixes",
                "Runs with a fix / 32",
            ],
            extra,
        )
    )
    out.append("## Model details")
    out.append(
        "Each row combines eight matched runs. These action counts cover executed choices, including fallback submissions."
    )
    by_model = []
    letters = []
    for m in MODELS:
        data = [r for r in rows if r["model"] == m]
        c = Counter(r["code"] for r in data)
        letters.append(
            [m, *[c[k] for k in ("A", "B", "C", "D", "E", "invalid", "limit")]]
        )
        for b in BUDGETS:
            x = [r for r in runs if r["model"] == m and r["budget"] == b]
            a = Counter(r["action"] for r in data if r["budget"] == b)
            by_model.append(
                [
                    f"{m} · {b}",
                    mean(x, "loss"),
                    mean(x, "independent_loss"),
                    mean(x, "fee"),
                    total(x, "wrong"),
                    total(x, "blocked"),
                    total(x, "invalid"),
                    *[a[k] for k in ("submit", "probe", "scan", "review", "defer")],
                ]
            )
    out.append(
        table(
            [
                "Configuration and budget",
                "Agent",
                "Independent",
                "Mean fees",
                "Wrong",
                "Blocked",
                "Invalid",
                "Submit",
                "Probe",
                "Scan",
                "Review",
                "Defer",
            ],
            by_model,
        )
    )
    out.append("### Response position check")
    out.append(
        "Raw response letters before enforcement. The action represented by a letter changes across tasks. Single-letter preferences can resemble varied spending."
    )
    out.append(
        table(
            ["Configuration", "A", "B", "C", "D", "E", "Invalid", "Output limit"],
            letters,
        )
    )
    return "\n\n".join(out) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("RESULTS.md").write_text(
        report(read(DATA), read(OUT / "experiment016-runs.jsonl"))
    )
