"""Exploratory case deletion after inspecting the high-stakes outcomes."""

from fractions import Fraction
from pathlib import Path
from replay import export, decimal
from replay import load, calls, OUT, cost_table, partitions, totals, winners, average


def diagnostic(rows, env):
    reference, _ = cost_table(rows, "reference")
    target, _ = cost_table(rows, env)
    splits = list(partitions())
    for omit in ["none", *sorted(next(iter(target.values())))]:
        loss = []
        matched = []
        miss = []
        for _, a, b in splits:
            train = [k for k in a if k != omit]
            test = [k for k in b if k != omit]
            held = totals(target, test)
            best = set(winners(held))
            for board, items in ((reference, loss), (target, matched)):
                chosen = winners(totals(board, train))
                items.append(average([held[m] for m in chosen]) / (2 * len(test)))
            miss.append(Fraction(len(set(chosen) - best), len(chosen)))
        yield omit, average(loss), average(matched), average(miss)


def render(rows):
    results = []
    out = [
        "# Exploratory sensitivity to individual defects",
        "",
        "After inspecting the high-stakes results, we dropped one defect at a time from its original side of each split, removing both expert rates. We then selected again and scored the remaining held-out cases. Each split has one side of seven defects and one of eight. The original balance is disturbed. Each split retains equal weight, with mean loss normalized by its own test size. The registered comparison still uses all 16 defects.",
        "",
    ]
    for env in ["no_fallback", "short", "stakes", "scarce"]:
        out.extend(
            [
                f"## {env}",
                "",
                "|Omitted|Reference loss|Matched loss|Saving|Matched miss|",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for k, ref, matched, miss in diagnostic(rows, env):
            results.append(
                dict(
                    environment=env,
                    omitted=k,
                    reference_loss=decimal(ref),
                    matched_loss=decimal(matched),
                    saving=decimal(ref - matched),
                    matched_miss=decimal(miss),
                )
            )
            out.append(
                f"|{k}|{float(ref):.3f}|{float(matched):.3f}|{float(ref - matched):+.3f}|{float(miss):.1%}|"
            )
        out.append("")
    return "\n".join(out), results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    rows = calls(load(OUT / "experiment021.jsonl"), True)
    report, results = render(rows)
    assert len(results) == 68
    export("-sensitivity", results)
    Path(__file__).with_name("SENSITIVITY.md").write_text(report)
