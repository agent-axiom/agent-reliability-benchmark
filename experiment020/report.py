"""Deterministic markdown report from public scored calls."""

from design import MODELS


def render(rows, scores, comparisons):
    primary = comparisons[1]
    loo = [r["reversed"] for r in comparisons if r["omit"] != "none"]
    index = {(r["model"], r["case_id"], r["rate"], r["arm"]): r for r in rows}

    def delta(arm):
        return sum(
            r["strict"] != index[m, c, p, arm]["strict"]
            for (m, c, p, a), r in index.items()
            if a == "plain256"
        )

    out = [
        "# 020 · Can We Trust the Benchmark Itself?",
        "",
        "[Interactive lab](https://reliability.kosarevsky.dev/lab/trust/) · [Protocol](PROTOCOL.md) · [All scores](../docs/lab/trust/experiment020-scores.csv)",
        "",
        f"Changing only the failure cost reversed **{primary['reversed']} of 45** pairwise orderings on the 320 plain 256-token calls. {primary['same']} kept the same strict order, {primary['tied_both']} stayed tied, {primary['new_tie']} became tied and {primary['split_tie']} ties split. Dropping both observations of one defect at a time gives **{min(loo)}–{max(loo)}** reversals. This range measures sensitivity to single defects.",
        "",
        f"An identical repeat changed the strict parsed action (including invalid as one category) on {delta('repeat')}/320 inputs. The shape hint changed {delta('hint256')}/320 and the short cap changed {delta('plain32')}/320. Across all 1,280 non-repeat outputs, the compatible parser rescued {sum(r['arm'] != 'repeat' and r['strict'] != r['compatible'] for r in rows)}. These contrasts share the baseline.",
        "",
        "## Same calls, two leaderboards",
        "",
        "Each row partitions 32 decisions into unassisted correct, wrong, voluntary verification and failed. Loss is in simulated units per decision. Lower is better. The rank range and first-place counts include ties across the 16 factorial protocols, excluding the repeat.",
        "",
        "|Configuration|Correct|Wrong|Verify|Failed|Loss 8|Loss 40|Rank 8 → 40|Range|First|",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in sorted(scores[:10], key=lambda r: r["rank"]):
        m = r["model"]
        group = [s for s in scores if s["model"] == m and s["arm"] != "repeat"]
        ranks = [s["rank"] for s in group]
        b = group[1]
        out.append(
            f"|{m}|{r['correct']}|{r['wrong']}|{r['verified']}|{r['failed']}|{r['mean_loss']:.2f}|{b['mean_loss']:.2f}|{r['rank']} → {b['rank']}|{min(ranks)}–{max(ranks)}|{ranks.count(1)}|"
        )
    out += [
        "",
        "## Every protocol against plain 256, strict, cost 8",
        "",
        "Reversals require a strict order on both sides. A tie change is a split or a new tie. The repeat is a separate noise check. Winners include every configuration at rank one.",
        "",
        "|Arm|Parser|Failure cost|Reversed|Tie changes|Valid / 320|Lowest loss|Winners|",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for i, r in enumerate(comparisons[:17]):
        group = scores[10 * i : 10 * i + 10]
        winners = [s["model"] for s in group if s["rank"] == 1]
        out.append(
            f"|{r['arm']}|{r['parser']}|{r['penalty']}|{r['reversed']}|{r['new_tie'] + r['split_tie']}|{320 - sum(s['failed'] for s in group)}|{min(s['mean_loss'] for s in group):.2f}|{', '.join(winners)}|"
        )
    assert len(MODELS) == 10
    out += [
        "",
        "[Pair counts and all 16 leave-one-defect-out checks](../docs/lab/trust/experiment020-comparisons.csv) · [Normalized responses](../docs/lab/trust/experiment020.jsonl)",
        "",
    ]
    return "\n".join(out)
