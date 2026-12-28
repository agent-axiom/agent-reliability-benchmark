"""Generate cohort and per-model tables from the public trace."""

from decimal import Decimal
from pathlib import Path
from design import MODELS, MODES, USD
from replay import OUT, read, score


def rate(n, d, k=100):
    return f"{Decimal(n) * k / d:.2f}" if d else "—"


def table(columns, rows):
    all_rows = [columns, ["---"] + ["---:"] * (len(columns) - 1), *rows]
    assert all(len(r) == len(columns) for r in all_rows)
    return "\n".join("|" + "|".join(map(str, r)) + "|" for r in all_rows)


def metrics(group):
    def n(field):
        return sum(r[field] for r in group)

    d = n("decisions")
    p = n("prompts")
    return [
        rate(n("stable"), p) if group[0]["mode"] != "vote" else "—",
        rate(n("pair_matches"), p),
        rate(n("cross_matches"), n("cross_n")),
        rate(n("valid"), d),
        rate(n("verified"), d),
        rate(n("fallback"), d),
        rate(n("wrong"), d),
        rate(n("loss"), d, 1),
        rate(n("accept_95") - n("accept_40"), d // 2),
    ]


def build(stats):
    text = [
        "# Experiment 019 · Interface bias",
        "[Lab](https://reliability.kosarevsky.dev/lab/interface-bias/) · [Protocol](PROTOCOL.md) · [All numerators and denominators](../docs/lab/interface-bias/experiment019-scores.csv)",
        "Each model faces 32 prompts on 16 defects. Four direct interfaces each receive six permutations and one repeat per prompt. Voting reuses the six letter ballots in two disjoint panels. Its two decisions have a different stability criterion.",
        "## Outcomes",
        "Six measures the percentage of prompts with one valid action on all six menus. Pair compares menus 1 and 4 or both majority decisions. Cross averages all nine comparisons across the two panels for direct interfaces, and the one panel comparison for voting. All three measures count missing decisions as failures. Cross and stable free correct are supplementary diagnostics.",
        "Valid is decision coverage. Check is voluntary verification. Fallback is automatic verification after invalid output or no majority. Wrong is the final error rate including fallback. Loss averages the simulated cost per decision. Accept Δ is the change in acceptance from 40% to 95% in percentage points. These measures exclude the repeat. Only Loss and Accept Δ are outside percentage units.",
    ]
    header = [
        "Interface",
        "Six",
        "Pair",
        "Cross",
        "Valid",
        "Check",
        "Fallback",
        "Wrong",
        "Loss",
        "Accept Δ",
    ]
    for name in ("Hosted", "MLX", *MODELS):
        g = [s for s in stats if name in (s["model"], s["cohort"])]
        text += [
            "### " + name,
            table(
                header, [[k, *metrics([s for s in g if s["mode"] == k])] for k in MODES]
            ),
        ]
    text += [
        "## Exact repeat control",
        "Use only prompts with seven valid answers in this interface. Compare the first decision with its identical repeat and with each of the five alternatives. The final column is the percentage point difference. Exclusion can change the mix of cases. A low match rate alone does not establish a menu effect.",
    ]
    rows = []
    for s in stats:
        if s["mode"] == "vote":
            continue
        a, b, d = s["repeated"], s["shifted"], s["repeat_n"]
        rows.append(
            [
                s["model"],
                s["mode"],
                d,
                rate(a, d),
                rate(b, d * 5),
                rate(5 * a - b, d * 5),
            ]
        )
    text.append(
        table(
            ["Model", "Interface", "Complete / 32", "Repeat %", "Shift %", "Gap (pp)"],
            rows,
        )
    )
    text += [
        "## Stable does not always mean useful",
        "Each cell gives the count of stable prompts that were correct for free, followed by deliberate verification and then a stable wrong answer. The three counts sum to the number of stable prompts out of 32. Voting requires two majorities rather than six matching decisions.",
    ]

    def parts(s):
        a, b = s["stable_free_correct"], s["stable_verify"]
        return f"{a} / {b} / {s['stable'] - a - b}"

    text.append(
        table(
            ["Model", *MODES],
            [[m, *[parts(s) for s in stats if s["model"] == m]] for m in MODELS],
        )
    )
    text += [
        "## Collection",
        "Invalid and truncated counts include the repeat. Hosted spend here reflects recorded token usage, excluding held reservations. Vote costs are part of letter collection. Replaying a vote in deployment requires three calls.",
        table(
            ["Model", "Interface", "Invalid", "Truncated", "USD"],
            [
                [
                    s["model"],
                    s["mode"],
                    s["invalid_calls"],
                    s["truncated_calls"],
                    f"{s['api_units'] / USD:.6f}",
                ]
                for s in stats
                if s["mode"] != "vote"
            ],
        ),
    ]
    return "\n\n".join(text) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    _, votes, stats = score(read(OUT / "experiment019.jsonl"), published=True)
    assert votes == read(OUT / "experiment019-votes.jsonl")
    assert stats == read(OUT / "experiment019-scores.jsonl")
    Path(__file__).with_name("RESULTS.md").write_text(build(stats))
