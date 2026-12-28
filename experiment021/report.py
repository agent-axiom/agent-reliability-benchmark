"""Publication tables with separate out-of-sample and full-bank results."""


def render(scores, summary):
    out = [
        "# 021 · Can a Benchmark Recommend the Wrong Model?",
        "",
        "[Interactive comparison](https://reliability.kosarevsky.dev/lab/selection/) · [Frozen design](PROTOCOL.md) · [Split decisions](../docs/lab/selection/experiment021-splits.csv)",
        "",
        "Each selector sees eight defects and commits to a model before scoring the other eight. Reference uses the same selection rule in every row. Matched uses the target environment for selection. Both face the same target at evaluation. Lower loss is better. Positive savings favor matching.",
        "",
        "## Mean loss per held-out decision",
        "",
        "|Target|Reference|Matched|Saving|Hindsight|Always verify|Matched better / equal / worse|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary:
        out.append(
            f"|{r['environment']}|{r['reference_loss']:.3f}|{r['matched_loss']:.3f}|{r['saving']:+.3f}|{r['hindsight_loss']:.3f}|{r['verify_cost']}|{r['matched_better']} / {r['same']} / {r['matched_worse']}|"
        )
    out += [
        "",
        "## Selection failures",
        "",
        "A miss means picking outside the set of best models on the held-out half. Ties in selection receive uniform weight. Regret is excess loss over the best single model on that half. The hindsight result uses test labels and is an optimistic lower bound for choosing a model. Even the reference control can miss the best held-out model.",
        "",
        "|Target|Different pick sets / 256|Reference miss|Matched miss|Reference regret|Matched regret|",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in summary:
        out.append(
            f"|{r['environment']}|{r['changed_sets']}|{r['reference_miss']:.1%}|{r['matched_miss']:.1%}|{r['reference_regret']:.3f}|{r['matched_regret']:.3f}|"
        )
    out += [
        "",
        "## Full-bank scores and selection frequencies",
        "",
        "Rank and loss here use all 32 decisions per model. The three percentage columns show each model’s share of selections under each rule across 256 overlapping splits. Counts separate correct unassisted actions, wrong actions, voluntary checks and unusable outputs. The no-fallback row reuses the reference outputs. The other targets use separate generations. Do not add API usage across scoring policies.",
        "",
    ]
    for env in summary:
        out += [
            f"### {env['environment']}",
            "",
            "|Model|Rank|Loss|Correct|Wrong|Check|Failed|Reference pick|Matched pick|Hindsight|",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in sorted(
            (s for s in scores if s["environment"] == env["environment"]),
            key=lambda s: s["rank"],
        ):
            out.append(
                f"|{r['model']}|{r['rank']}|{r['mean_loss']:.2f}|{r['correct']}|{r['wrong']}|{r['verified']}|{r['failed']}|{r['reference_share']:.1%}|{r['matched_share']:.1%}|{r['hindsight_share']:.1%}|"
            )
        out.append("")
    return "\n".join(out)
