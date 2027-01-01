"""Read bilingual replay output, or describe only directly observed counts."""

import json
import re
import unicodedata
from pathlib import Path

from replay_template import simple_metric
from translate_ru import validate


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate field in replay data")
    return obj


def plain(text):
    if (
        not isinstance(text, str)
        or not text.strip()
        or re.search(r"@|://|www\.|[<>\x00-\x1f\x7f-\x9f\u2028\u2029]", text, re.I)
    ):
        raise ValueError(
            "Expected plain, single-line finding without links or mentions"
        )
    return unicodedata.normalize("NFC", " ".join(text.split()))


def explicit(path, translator):
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(obj, dict) or set(obj) not in ({"en"}, {"en", "ru"}):
        raise ValueError(f"Expected en and optional ru in {path.name}")
    en = plain(obj["en"])
    if "ru" in obj:
        result = [obj["ru"]]
    elif translator is not None:
        result = translator([en])
    else:
        raise ValueError(f"Missing Russian finding in {path.name}")
    validate([en], result)
    return en, plain(result[0])


def scores(rows, candidates):
    models = [row.get("model") for row in rows]
    if not all(isinstance(m, str) and m.strip() for m in models) or len(
        set(models)
    ) != len(rows):
        return None
    calls = rows[0].get("calls")
    hits = [row.get("hits") for row in rows]
    if (
        type(calls) is not int
        or calls <= 0
        or any(
            type(row.get("calls")) is not int or row["calls"] != calls for row in rows
        )
        or any(type(h) is not int or not 0 <= h <= calls for h in hits)
    ):
        return None
    lo, hi = min(hits), max(hits)
    count = str(lo) if lo == hi else f"{lo}–{hi}"
    model = "candidate model" if candidates else "model"
    ru = "модель-кандидат" if candidates else "модель"
    if len(rows) == 1:
        model, ru = f"The {model}", ru.capitalize()
    else:
        model, ru = f"Each {model}", f"Каждая {ru}"
    return (
        f"{model} gave a correct answer in {count} of {calls} calls.",
        f"{ru} ответила верно в {count} из {calls} случаев.",
    )


def finding(
    number: str, folder: Path, outputs: set[str], translator=None
) -> tuple[str, str] | None:
    """Only use generated sidecars. The response transcript is a replay input."""
    stem = f"experiment{number}"
    if f"{stem}-finding.json" in outputs:
        return explicit(folder / f"{stem}-finding.json", translator)

    by_model = f"{stem}-scores.jsonl" in outputs
    path = folder / (f"{stem}-scores.jsonl" if by_model else f"{stem}.jsonl")
    if not by_model and not path.exists():
        return None
    with path.open(encoding="utf-8") as stream:
        rows = [
            json.loads(line, object_pairs_hook=unique_fields)
            for line in stream
            if line.strip()
        ]
    if not rows or not all(isinstance(row, dict) for row in rows):
        return None

    candidates = by_model and any("role" in row for row in rows)
    if candidates:
        if any(row.get("role") not in ("candidate", "pilot") for row in rows):
            return None
        rows = [row for row in rows if row["role"] == "candidate"]
        if not rows:
            return None
    groups = ("arm", "condition", "cohort", "group", "split", "variant")
    if not by_model:
        groups += ("model", "role")
    if any(row.get(k) != rows[0].get(k) for row in rows for k in groups):
        return None
    if by_model:
        return scores(rows, candidates)

    # Keep the raw-data fallback as strict as the generated replay. In
    # particular, do not pick "correct" if a different outcome is also present.
    metric = simple_metric(rows)
    if metric not in ("correct", "passed"):
        return None
    total, count = len(rows), sum(row[metric] for row in rows)
    if metric == "correct":
        return (
            f"The response was correct in {count} of {total} trials.",
            f"Верных ответов — {count} из {total}.",
        )
    return (
        f"The check passed in {count} of {total} trials.",
        f"Пройдено проверок — {count} из {total}.",
    )
