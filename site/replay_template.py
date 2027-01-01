"""Replay a declared metric, recognized protocol or explicit recorded outcome."""

import json
from pathlib import Path

from replay_description import described_metrics
from replay_early import _EARLY_CHOICES, early_metrics
from replay_late import late_metrics
from replay_mid import mid_metrics
from replay_sources import description_snapshot

LAB = "docs/lab/__SLUG__"
FLAGS = ("correct", "passed", "hit")
GROUPS = ("model", "role", "arm", "condition", "cohort", "group", "split", "variant")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate field in a recorded response")
    return obj


def invalid(value):
    raise ValueError(f"Invalid JSON number: {value}")


def simple_metric(rows):
    flags = [key for key in FLAGS if any(key in row for row in rows)]
    pairs = any("hits" in row or "calls" in row for row in rows)
    if len(flags) == 1 and not pairs:
        flag = flags[0]
        if all(type(row.get(flag)) is bool for row in rows):
            return flag
    if (
        pairs
        and not flags
        and all(
            type(row.get("hits")) is int
            and type(row.get("calls")) is int
            and 0 <= row["hits"] <= row["calls"]
            and row["calls"] > 0
            for row in rows
        )
    ):
        return "hits/calls"
    return None


def counts(rows, metric):
    result = {"records": len(rows)}
    if metric == "hits/calls":
        result.update(
            hits=sum(r["hits"] for r in rows), calls=sum(r["calls"] for r in rows)
        )
    elif metric:
        result["true"] = sum(r[metric] for r in rows)
    return result


def metric_for(rows, folder=None, stem=None, statements=()):
    """Identify a metric only after validating the observations it requires."""
    return summarize(rows, folder, stem, statements)["metric"]


def summarize(rows, folder=None, stem=None, statements=()):
    """Study designs are identified by their observations, never by a lab number."""
    if statements:
        return described_metrics(rows, statements)
    matches = []
    for protocol in (early_metrics, mid_metrics, late_metrics):
        result = protocol(rows, folder, stem)
        if result is not None:
            matches.append(result)
    metric = simple_metric(rows)
    if matches:
        if len(matches) != 1 or metric:
            raise ValueError("Ambiguous replay protocol")
        metric, total, groups, text = matches[0]
        return {"metric": metric, "total": total, "groups": groups, "finding": text}
    keys = [
        k for k in GROUPS if all(type(row.get(k)) in (str, int, bool) for row in rows)
    ]
    groups = {}
    if keys:
        for row in rows:
            labels = {k: row[k] for k in keys}
            key = json.dumps(labels, sort_keys=True)
            groups.setdefault(key, []).append(row)
    return {
        "metric": metric,
        "total": counts(rows, metric),
        "groups": [
            {"by": json.loads(key), **counts(groups[key], metric)}
            for key in sorted(groups)
        ],
    }


def finding(summary, rows):
    if "finding" in summary:
        return summary["finding"]
    # Describe exactly what was recorded, without inferring model roles or winners.
    metric, total = summary["metric"], summary["total"]
    if not metric:
        return None
    if metric == "hits/calls":
        hits, calls = total["hits"], total["calls"]
        hit_word = "hit" if hits == 1 else "hits"
        call_word = "call" if calls == 1 else "calls"
        return {
            "en": f"The records show {hits} {hit_word} across {calls} {call_word}.",
            "ru": f"Всего попаданий — {hits}, вызовов — {calls}.",
        }
    hits, n = total["true"], total["records"]
    records = "record" if n == 1 else "records"
    if metric == "correct":
        return {
            "en": f"Responses were marked correct in {hits} of {n} {records}.",
            "ru": f"Ответов с отметкой «верно» — {hits} из {n}.",
        }
    if metric == "passed":
        return {
            "en": f"The check passed in {hits} of {n} {records}.",
            "ru": f"Успешных проверок — {hits} из {n}.",
        }
    return {
        "en": f"A hit was recorded in {hits} of {n} {records}.",
        "ru": f"Записей с попаданием — {hits} из {n}.",
    }


def main():
    experiment = Path(__file__).resolve().parent
    folder = experiment.parent / LAB
    raw = folder / f"{experiment.name}.jsonl"
    if not raw.is_file():
        raise SystemExit(f"Add {LAB}/{raw.name} before running this replay.")
    with raw.open(encoding="utf-8") as stream:
        rows = [
            json.loads(line, object_pairs_hook=unique, parse_constant=invalid)
            for line in stream
            if line.strip()
        ]
    if not rows or not all(isinstance(row, dict) and row for row in rows):
        raise ValueError(f"Expected nonempty JSON objects in {raw.name}")
    statements, fingerprint = description_snapshot(folder, experiment)
    summary = summarize(rows, folder, experiment.name, statements)
    summary["description_sha256"] = fingerprint
    # The labels may arrive in a later push. Record that possibility even if
    # the original, frozen answer key was sufficient for this first replay.
    if not statements and rows[0].keys() == _EARLY_CHOICES:
        summary["case_file"] = (folder / f"{experiment.name}-cases.jsonl").is_file()
    text = finding(summary, rows)
    summary.pop("finding", None)
    for suffix, result in (("counts", summary), ("finding", text)):
        if result is not None:
            output = folder / f"{experiment.name}-{suffix}.json"
            output.write_text(
                json.dumps(
                    result,
                    ensure_ascii=False,
                    sort_keys=True,
                    indent=2,
                    allow_nan=False,
                )
                + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
