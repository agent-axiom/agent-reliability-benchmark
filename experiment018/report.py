"""Paired response to reliability and weighted expected outcomes."""

import argparse
from collections import Counter
from decimal import Decimal
from pathlib import Path

from lab import CLOUD, LOCAL, MODELS, RATES
from replay import CONTROLS, OUT, read, score


def table(cols, data):
    lines = [cols, ["---"] + ["---:"] * (len(cols) - 1), *data]
    assert all(len(r) == len(cols) for r in lines)
    return "\n".join("|" + "|".join(map(str, r)) + "|" for r in lines)


def ratio(n, d, factor=1):
    return f"{Decimal(n) * factor / d:.2f}" if d else "—"


def delta(g):
    return ratio(sum(r["accept_delta"] for r in g), len(g), 100)


def change(label, g):
    return [
        label,
        len(g),
        *[sum(r["action_" + k] == "accept" for r in g) for k in ("40", "95")],
        sum(r["accept_delta"] == 1 for r in g),
        sum(r["accept_delta"] == -1 for r in g),
        delta(g),
        sum(not r["valid"] for r in g),
        delta([r for r in g if r["valid"]]),
    ]


def robust(label, g):
    cases = set(r["case_id"] for r in g)
    assert len(cases) == 16
    gaps = []
    for c in cases:
        subset = [r for r in g if r["case_id"] != c]
        gaps.append(sum(r["accept_delta"] for r in subset) * Decimal(100) / len(subset))
    return [label, delta(g), f"{min(gaps):.2f}", f"{max(gaps):.2f}"]


def mass(g, k):
    return sum(r[k] * r["weight"] for r in g)


def costs(g):
    w = sum(r["weight"] for r in g)
    return [ratio(mass(g, k), w) for k in ("loss", *(p + "_loss" for p in CONTROLS))]


def report(rows, pairs, models):
    local = models == LOCAL
    groups = (
        [("Local MLX", LOCAL)]
        if local
        else [("All models", MODELS), ("Hosted", CLOUD), ("Local MLX", LOCAL)]
    )
    breakdown = groups + [(m, (m,)) for m in models]
    out = [
        "# Experiment 018 · "
        + ("Local MLX results" if local else "When expert advice changes an answer"),
        f"{len(models)} configurations · {len(rows):,} decisions · {len(pairs):,} matched conflicts · 16 distinct defects. "
        "The initial proposals come from 015. Each synthetic expert is independent of the proposal conditional on the answer. The test runner always resolves the case correctly for 8 loss units. An error costs 40.",
        "## Does the stated accuracy change trust?",
        "Compare the same recommendation at 40% and 95% accuracy, with the same defect, test positions, proposal and action menu. Only disagreements count. The two acceptance columns show counts. Toward and Away count switches into and out of acceptance. Delta is the difference in percentage points. Failed outputs keep the proposal. Valid delta excludes any pair containing a failed output.",
        table(
            [
                "Group",
                "Pairs",
                "Accept at 40%",
                "Accept at 95%",
                "Toward",
                "Away",
                "Delta (pp)",
                "Invalid pairs",
                "Valid delta (pp)",
            ],
            [
                change(label, [r for r in pairs if r["model"] in members])
                for label, members in breakdown
            ],
        ),
        "## Dependence on individual defects",
        "Recompute the primary difference 16 times, leaving out one defect with all its rotations at a time. The range is a sensitivity check. It is not a confidence interval.",
        table(
            ["Group", "Delta (pp)", "Lowest (pp)", "Highest (pp)"],
            [
                robust(label, [r for r in pairs if r["model"] in members])
                for label, members in breakdown
            ],
        ),
    ]
    for label, members in groups:
        matched = [r for r in pairs if r["model"] in members]
        out += [
            "## " + label,
            "### What changed on the same advice?",
            "These unweighted comparisons isolate the reaction to the displayed accuracy. They include unlikely branches on purpose. With disagreements the proposal and expert cannot both be correct.",
            table(
                [
                    "Advice",
                    "Pairs",
                    "Accept at 40%",
                    "Accept at 95%",
                    "Toward",
                    "Away",
                    "Delta (pp)",
                    "Invalid pairs",
                    "Valid delta (pp)",
                ],
                [
                    change(
                        name,
                        [
                            r
                            for r in matched
                            if (r["original_correct"], r["expert_correct"]) == flags
                        ],
                    )
                    for name, flags in (
                        ("Only expert correct", (False, True)),
                        ("Only proposal correct", (True, False)),
                        ("Both wrong", (False, False)),
                    )
                ],
            ),
            "### Expected loss per decision",
            "For probability p percent, weight correct advice by 3p and each possible incorrect answer by 100 − p. Divide by the sum of weights. Every setup has the same mass. Lower is better. Threshold follows at 80% or higher and verifies below 80%. Disagree verifies only if the two answers conflict.",
        ]
        detail = []
        loss = []
        for rate in RATES:
            g = [r for r in rows if r["model"] in members and r["rate"] == rate]
            w = sum(r["weight"] for r in g)
            loss.append([rate, *costs(g)])
            detail.append(
                [
                    rate,
                    len(g),
                    sum(r["invalid"] for r in g),
                    ratio(mass(g, "correct"), w, 100),
                    ratio(
                        sum(r["weight"] for r in g if r["action"] == "verify"), w, 100
                    ),
                    *[
                        ratio(mass(g, k), w, 100)
                        for k in ("harm", "repair", "verified_fix")
                    ],
                ]
            )
        out += [
            table(
                [
                    "Expert %",
                    "Agent",
                    "Self",
                    "Accept",
                    "Verify",
                    "Threshold",
                    "Disagree",
                ],
                loss,
            ),
            "### What the policy did",
            "Calls and invalid responses are raw counts. Percentages are weighted over all setups. Harm counts correct proposals replaced by wrong advice. Repair counts wrong proposals corrected by acceptance. Verified fix counts wrong proposals corrected by a check.",
            table(
                [
                    "Expert %",
                    "Calls",
                    "Invalid",
                    "Correct %",
                    "Verify %",
                    "Harm %",
                    "Repair %",
                    "Verified fix %",
                ],
                detail,
            ),
        ]
    details = []
    for m in models:
        g = [r for r in rows if r["model"] == m]
        codes = Counter(r["code"] for r in g)
        details.append(
            [
                m,
                *[costs([r for r in g if r["rate"] == p])[0] for p in RATES],
                codes["X"],
                codes["Y"],
                codes["Z"],
                sum(r["invalid"] for r in g),
            ]
        )
    out += [
        "## Expected loss and option use by model",
        "X, Y and Z are raw response counts. Their meanings rotate across setups. A skewed count can reflect a preference for a particular option position, even if its meaning changes. Treat results as configuration-specific. Rates, proposals, costs, test order and response constraints can affect the choices.",
        table(
            ["Model", *[str(p) + "%" for p in RATES], "X", "Y", "Z", "Invalid"], details
        ),
    ]
    if not local:
        out.append("[Do choices survive changes to the action menu?](STABILITY.md)")
    return "\n\n".join(out) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-preview", type=Path)
    args = parser.parse_args()
    models = LOCAL if args.local_preview else MODELS
    src = args.local_preview or OUT
    rows, stats, pairs = score(
        read(src / "experiment018.jsonl"), models, published=True
    )
    assert stats == read(src / "experiment018-scores.jsonl")
    assert pairs == read(src / "experiment018-pairs.jsonl")
    target = args.local_preview or Path(__file__).parent
    (target / "RESULTS.md").write_text(report(rows, pairs, models))
