"""Replay matched menu rotations and separate label invariance from action invariance."""

import argparse
import json
from pathlib import Path

from lab import CLOUD, LOCAL, MODELS
from replay import OUT, RAW, USD, grade, paired, read, save, score
from report import ratio, table
from rotation import menu_cases


def measure(model, primary, rows):
    groups = {}
    for r in rows:
        g = groups.setdefault(r["id"], {})
        assert r["offset"] not in g
        g[r["offset"]] = r
    stats = dict(
        model=model,
        decisions=len(rows),
        api_units=sum(r["api_units"] for r in rows),
        invalid=sum(r["invalid"] for r in rows),
        triples=len(groups),
        valid_triples=0,
        same_action=0,
        same_letter=0,
        mixed=0,
        repeat_pairs=0,
        repeat_matches=0,
        quartets=0,
        original_matches=0,
        shift1_matches=0,
        shift2_matches=0,
        complete_conflicts=0,
        primary_toward=0,
        primary_away=0,
        menu_toward=0,
        menu_away=0,
        opposite_switches=0,
    )
    valid = set()
    for key, g in groups.items():
        assert set(g) == {0, 1, 2}
        base = primary[key]
        complete = not any(r["invalid"] for r in g.values())
        if complete:
            valid.add(key)
            stats["valid_triples"] += 1
            action = len({r["action"] for r in g.values()}) == 1
            letter = len({r["code"] for r in g.values()}) == 1
            assert not (action and letter)
            stats["same_action"] += action
            stats["same_letter"] += letter
            stats["mixed"] += not (action or letter)
        if not base["invalid"] and not g[0]["invalid"]:
            stats["repeat_pairs"] += 1
            stats["repeat_matches"] += base["action"] == g[0]["action"]
            if complete:
                stats["quartets"] += 1
                for i, field in enumerate(
                    ("original_matches", "shift1_matches", "shift2_matches")
                ):
                    stats[field] += base["action"] == g[i]["action"]

    for pair in paired(primary.values()):
        lo, hi = pair["id_40"], pair["id_95"]
        if not pair["valid"] or not {lo, hi} <= valid:
            continue
        stats["complete_conflicts"] += 1
        stats["primary_toward"] += pair["accept_delta"] == 1
        stats["primary_away"] += pair["accept_delta"] == -1
        changes = [
            int(groups[hi][i]["action"] == "accept")
            - int(groups[lo][i]["action"] == "accept")
            for i in range(3)
        ]
        stats["menu_toward"] += changes.count(1)
        stats["menu_away"] += changes.count(-1)
        stats["opposite_switches"] += 1 in changes and -1 in changes
    return stats


def replay_menu(primary, records, models=MODELS, *, published=False):
    idx = {}
    for r in records:
        key = (r["model"], r["id"], r["offset"] if published else None)
        assert key not in idx
        idx[key] = r
    assert len(idx) == 576 * len(models)
    rows, stats = [], []
    for m in models:
        base = {r["id"]: r for r in primary if r["model"] == m}
        assert len(base) == 544
        per_model = []
        for c in menu_cases(m):
            key = c["base_id"]
            offset = c["offset"]
            r = idx.pop((m, key, offset) if published else (m, c["id"], None))
            raw = {k: r[k] for k in RAW}
            raw["id"] = c["id"]
            row = dict(
                grade(raw, c),
                id=key,
                offset=offset,
                **{"option_" + k: v for k, v in c["menu"].items()},
            )
            assert row["conflict"] and row["rate"] in (40, 95)
            if published:
                assert json.dumps(r, sort_keys=True) == json.dumps(
                    row, sort_keys=True
                ), "Menu replay mismatch"
            else:
                assert set(r) == set(RAW)
            per_model.append(row)
        rows.extend(per_model)
        stats.append(measure(m, base, per_model))
    assert not idx
    assert (
        sum(r["api_units"] for r in primary) + sum(s["api_units"] for s in stats)
        <= 5 * USD
    )
    return rows, stats


def aggregate(stats, models):
    group = [s for s in stats if s["model"] in models]
    assert len(group) == len(models)
    return {k: sum(s[k] for s in group) for k in group[0] if k != "model"}


def report(stats):
    groups = [("All models", MODELS), ("Hosted", CLOUD), ("Local MLX", LOCAL)] + [
        (m, [m]) for m in MODELS
    ]
    patterns, repeats, switches = [], [], []
    for label, models in groups:
        s = aggregate(stats, models)
        v, q, n = s["valid_triples"], s["quartets"], s["complete_conflicts"]
        patterns.append(
            [
                label,
                s["invalid"],
                f"{v}/{s['triples']}",
                s["same_action"],
                s["same_letter"],
                s["mixed"],
                ratio(s["same_action"], v, 100),
                ratio(s["same_action"], s["triples"], 100),
            ]
        )
        repeats.append(
            [
                label,
                f"{s['repeat_matches']}/{s['repeat_pairs']}",
                q,
                ratio(s["original_matches"], q, 100),
                ratio(s["shift1_matches"], q, 100),
                ratio(s["shift2_matches"], q, 100),
                ratio(
                    2 * s["original_matches"]
                    - s["shift1_matches"]
                    - s["shift2_matches"],
                    2 * q,
                    100,
                ),
            ]
        )
        switches.append(
            [
                label,
                n,
                s["primary_toward"],
                s["primary_away"],
                ratio(s["primary_toward"] - s["primary_away"], n, 100),
                s["menu_toward"],
                s["menu_away"],
                ratio(s["menu_toward"] - s["menu_away"], 3 * n, 100),
                s["opposite_switches"],
            ]
        )
    return (
        "\n\n".join(
            [
                "# Experiment 018 · Does the same action survive a menu change?",
                "[Follow-up design](MENU.md) · [Primary results](RESULTS.md) · [Per-model counts](../docs/lab/expert/experiment018-stability.csv) · [Inspect individual decisions](https://reliability.kosarevsky.dev/lab/expert/#stability)",
                "After a local pilot, we tested 192 disagreement prompts per configuration at 40% and 95% expert accuracy. Each prompt has three new responses. One repeats the original menu and two rotate its meanings. The test order stays fixed. The original DeepSeek check is included once.",
                "## Same action or same letter?",
                "Each action visits X, Y and Z once. If a model always chooses Z, it performs three different actions. A complete triple falls into exactly one category. Mixed means both letter and action changed. Invalid counts individual failures. Valid counts complete triples. The floor treats every incomplete triple as unstable. Counts are pooled across prompts.",
                table(
                    [
                        "Group",
                        "Invalid",
                        "Valid / total",
                        "Same action",
                        "Same letter",
                        "Mixed",
                        "Action %",
                        "Floor %",
                    ],
                    patterns,
                ),
                "## How often did a repeat alone change the answer?",
                "The first column counts action matches between the original and its exact repeat on all valid pairs. The remaining comparisons use only prompts with four valid outputs. Each percentage compares the original action with one follow-up action. Gap is repeat agreement minus the mean of both shifted agreements, in percentage points. A positive gap means the action changed more often with a shifted menu.",
                table(
                    [
                        "Group",
                        "Matches / valid pairs",
                        "Quartets",
                        "Repeat %",
                        "Shift 1 %",
                        "Shift 2 %",
                        "Gap (pp)",
                    ],
                    repeats,
                ),
                "## Does the acceptance change persist?",
                "Match the same recommendation at 40% and 95% and require all eight outputs to be valid. Toward and away count switches into and out of acceptance. The primary change uses one pair per conflict. The menu change pools three pairs per conflict, including the repeat. Opposite counts conflicts where one assignment switched toward acceptance and another switched away.",
                table(
                    [
                        "Group",
                        "Conflicts",
                        "Primary toward",
                        "Primary away",
                        "Primary Δ (pp)",
                        "Menu toward",
                        "Menu away",
                        "Menu Δ (pp)",
                        "Opposite",
                    ],
                    switches,
                ),
                "These results describe 16 defects under three cyclic assignments out of six permutations. Position and label move together. Sampling and backend changes can contribute to disagreements. A stable decision can be wrong. These comparisons weight each matched conflict equally and do not estimate probability-weighted loss.",
            ]
        )
        + "\n"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("records", type=Path, nargs="?")
    args = parser.parse_args()
    primary, _, _ = score(read(OUT / "experiment018.jsonl"), published=True)
    records = (
        [r for m in MODELS for r in read(args.records / "menu" / (m + ".jsonl"))]
        if args.records
        else read(OUT / "experiment018-menu.jsonl")
    )
    rows, stats = replay_menu(primary, records, published=args.records is None)
    save(OUT, "experiment018-menu", rows, False)
    save(OUT, "experiment018-stability", stats)
    Path(__file__).with_name("STABILITY.md").write_text(report(stats))
    print(aggregate(stats, MODELS))
