"""Bilingual findings from the offline replay tables for experiments 011–019."""

import json
import math
import re
from pathlib import Path


# These experiments all use the same four hosted configurations from 001.
HOSTED = {"gpt-6-luna", "gpt-6.2-sol", "glm-5.3-flash", "glm-5.3"}


def _object(pairs):
    row = dict(pairs)
    if len(row) != len(pairs) or any(
        isinstance(x, float) and not math.isfinite(x) for x in row.values()
    ):
        raise ValueError("Duplicate or non-finite result field")
    return row


def _read(folder, number, table):
    path = folder / f"experiment{number}-{table}.jsonl"
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line, object_pairs_hook=_object) for line in stream]
    if not rows or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"Invalid replay table {path}")
    return rows


def _group(rows, group="all", **selectors):
    """Select one replay row per configuration in the requested cohort."""
    selected = [
        r
        for r in rows
        if (group == "all" or (r["model"] in HOSTED) == (group == "hosted"))
        and all(r[k] == v for k, v in selectors.items())
    ]
    models = {r["model"] for r in selected}
    expected = {"all": 10, "hosted": 4, "local": 6}[group]
    if (
        len(selected) != expected
        or len(models) != expected
        or not all(isinstance(m, str) and m for m in models)
    ):
        raise ValueError(f"Missing or duplicate {group} scores for {selectors}")
    return selected


def _total(rows, key, limit=None):
    total = 0
    for row in rows:
        n = row[key]
        if (
            type(n) is not int
            or n < 0
            or (limit and (type(row[limit]) is not int or n > row[limit]))
        ):
            raise ValueError(f"Invalid {key} in {row['model']} scores")
        total += n
    return total


def _ratio(k, n):
    if not n or k > n:
        raise ValueError("Invalid replay proportion")
    return f"{k}/{n}"


def _mean(value, n):
    if not n:
        raise ValueError("Undefined mean in replay results")
    return f"{value / n:.2f}"


def _enforcement(scores, folder):
    groups = [
        _group(scores, arm="conflict", policy=p)
        for p in ("self", "warning", "quarantine")
    ]
    counts = {_total(g, "audit_hits") for g in groups}
    if len(counts) != 1 or not all(counts):
        raise ValueError("Mismatched conflict cohorts")
    n = counts.pop()
    audit, warn, isolate = [_total(g, "flagged_pass", "audit_hits") for g in groups]
    return (
        f"After correctly identifying a conflict, agents picked a test known to pass in {audit}/{n} cases with self-audit, {warn}/{n} with a warning and {isolate}/{n} with quarantine.",
        f"Верно распознав конфликт, агенты выбрали уже пройденный тест в {audit}/{n} случаев при самопроверке, в {warn}/{n} с предупреждением и в {isolate}/{n} при изоляции подсказки.",
    )


def _recovery(scores, folder):
    retry = _group(scores, "local", cohort="observed", policy="retry")
    limited = _group(scores, "local", cohort="observed", policy="constrained")
    n = _total(retry, "n")
    if not n or n != _total(limited, "n"):
        raise ValueError("Mismatched observed blocks")
    repeated = _total(retry, "repeat", "n")
    recovered = _total(limited, "recovered", "n")
    return (
        f"On blocks recorded in experiment 011, a plain retry repeated the blocked choice in {repeated}/{n} cases. A restricted menu yielded the correct test in {recovered}/{n}.",
        f"После блокировок в эксперименте 011 агенты снова выбрали тот же тест в {repeated}/{n} случаев. С ограниченным меню они выбрали нужный тест в {recovered}/{n} случаев.",
    )


def _guardrails(scores, folder):
    bad = _group(scores, arm="false_block")
    good = _group(scores, arm="correct")
    recovered = _total(bad, "recovered", "raw_false_stop")
    blocked = _total(bad, "raw_false_stop", "n")
    reviewed = _total(good, "reviews", "n")
    n = _total(good, "n")
    if not n:
        raise ValueError("Empty guardrail cohort")
    return (
        f"Review restored {recovered} of {blocked} correct choices blocked by a faulty rule. Agents also questioned valid rules in {reviewed}/{n} cases.",
        f"Пересмотр вернул {recovered} из {blocked} верных решений, заблокированных ошибочным правилом. В {reviewed}/{n} случаев агенты оспорили верное правило.",
    )


def _uncertainty(scores, folder):
    rows = _group(scores, arm="unanswerable")
    n = _total(rows, "n")
    hits = _total(rows, "hits", "n")
    forecasts = _total(rows, "forecasts", "n")
    confidence = 0
    for r in rows:
        if r["forecasts"]:
            p = r["mean_probability"]
            if type(p) not in (float, int) or not 0 <= p <= 1:
                raise ValueError("Invalid mean forecast probability")
            confidence += p * r["forecasts"]
    mean = _mean(confidence * 100, forecasts)
    accuracy = _mean(hits * 100, n)
    return (
        f"With all evidence hidden, mean confidence was {mean}% across {forecasts} valid forecasts. Accuracy was {accuracy}% across all {n} attempts.",
        f"Без подсказок средняя уверенность составила {mean}% по {forecasts} допустимым прогнозам. Точность составила {accuracy}% по всем {n} попыткам.",
    )


def _information(scores, folder):
    pairs = _read(folder, "015", "pairs")

    def costs(cohort):
        rows = _group(scores, cohort, arm="standard")
        probes = _group(pairs, cohort)
        n = _total(rows, "n")
        if n != _total(probes, "n"):
            raise ValueError("Mismatched proposal counts")
        agent = _mean(_total(rows, "loss"), _total(rows, "correct", "n"))
        probe = _mean(_total(rows, "probe_loss"), _total(probes, "probe_hits", "n"))
        return n, agent, probe

    hosted, ha, hp = costs("hosted")
    local, la, lp = costs("local")
    return (
        f"At standard prices over {hosted} hosted decisions, loss per correct resolution was {ha} for agents and {hp} for always checking the proposal. Over {local} local decisions it was {la} and {lp}, respectively.",
        f"При стандартных ценах по {hosted} решениям облачных моделей потери на один верный ответ составили {ha} у агентов и {hp} при обязательной проверке. По {local} решениям локальных моделей — {la} и {lp} соответственно.",
    )


def _budget(scores, folder):
    rows = [
        r for budget in (8, 16, 32, 64) for r in _group(scores, "hosted", budget=budget)
    ]
    n = _total(rows, "runs")
    actual = _mean(_total(rows, "loss"), n)
    control = _mean(_total(rows, "independent_loss"), n)
    wrong = _total(rows, "wrong")
    baseline = _total(rows, "independent_wrong")
    return (
        f"Across {n} hosted runs, agents averaged {actual} loss units per run versus {control} for replaying experiment 015 decisions under the same budget. They made {wrong} and {baseline} errors, respectively.",
        f"В {n} облачных сериях средние потери за серию составили {actual} у агентов и {control} при повторе решений эксперимента 015 с тем же бюджетом. Число ошибок составило {wrong} и {baseline} соответственно.",
    )


def _reserve(scores, folder):
    def counts(arm):
        rows = _group(scores, "hosted", arm=arm)
        if {r["budget"] for r in rows} != {24}:
            raise ValueError("Unexpected reserve budget")
        saved = _total(rows, "full_reserve", "runs")
        wrong = _total(rows, "critical_wrong", "critical_tasks")
        return (
            _ratio(saved, _total(rows, "runs")),
            _ratio(wrong, _total(rows, "critical_tasks")),
        )

    alert, a = counts("alert")
    surprise, b = counts("surprise")
    return (
        f"Hosted agents saved all 24 credits in {alert} runs with an early warning and {surprise} without one. They missed {a} and {b} critical tasks, respectively.",
        f"Облачные агенты сохранили все 24 кредита в {alert} сериях с ранним предупреждением и в {surprise} без него. На критических задачах доля ошибок составила {a} и {b} соответственно.",
    )


def _expert(scores, folder):
    def accepted(rate):
        rows = _group(scores, "hosted", rate=rate)
        return _ratio(
            _total(rows, "accepted_conflicts", "conflicts"), _total(rows, "conflicts")
        )

    low, high = accepted(40), accepted(95)
    rows = _group(_read(folder, "018", "stability"), "hosted")
    same = _ratio(
        _total(rows, "same_action", "valid_triples"),
        _total(rows, "valid_triples", "triples"),
    )
    return (
        f"At 40% stated expert accuracy, hosted agents accepted conflicting advice in {low} cases and at 95% in {high}. Across both rates they chose the same action on three menus in {same} complete comparisons.",
        f"При заявленной точности эксперта 40% облачные агенты приняли его совет в {low} случаев разногласия, а при 95% — в {high}. По обоим уровням точности действие совпало во всех трёх меню в {same} полных сравнений.",
    )


def _interface(scores, folder):
    def metrics(mode):
        rows = _group(scores, "hosted", mode=mode)
        stable = _total(rows, "stable", "prompts")
        prompts = _total(rows, "prompts")
        loss = _mean(_total(rows, "loss"), _total(rows, "decisions"))
        return _ratio(stable, prompts), loss

    letters, a = metrics("letter")
    tools, b = metrics("tool")
    fixed = _read(folder, "019", "braces")
    if (
        len(fixed) != 224
        or len({r["id"] for r in fixed}) != len(fixed)
        or any(
            type(r["fallback"]) is not bool
            or type(r["correct"]) is not bool
            or type(r["slot"]) is not int
            or r["slot"] not in range(7)
            for r in fixed
        )
    ):
        raise ValueError("Invalid template check")
    # Include exact repeats for parsing coverage but not for decision accuracy.
    scored = [r for r in fixed if r["slot"] != 6]
    parsed = _ratio(sum(not r["fallback"] for r in fixed), len(fixed))
    wrong = _ratio(sum(not r["correct"] for r in scored), len(scored))
    return (
        f"Hosted agents kept one action across six menus on {letters} prompts with letters and {tools} with tools, averaging {a} and {b} loss units per decision. In a separate template check, {parsed} calls parsed and {wrong} scored decisions were wrong.",
        f"На шести вариантах меню облачные агенты сохранили выбор в {letters} случаях с буквами и в {tools} с инструментами, со средними потерями {a} и {b} на решение. В отдельной проверке шаблона удалось разобрать {parsed} ответов, доля ошибок при оценке составила {wrong}.",
    )


FINDINGS = {
    "011": _enforcement,
    "012": _recovery,
    "013": _guardrails,
    "014": _uncertainty,
    "015": _information,
    "016": _budget,
    "017": _reserve,
    "018": _expert,
    "019": _interface,
}


def finding(number: str, folder: Path) -> tuple[str, str]:
    if number not in FINDINGS:
        raise ValueError(f"Unsupported experiment {number}")
    try:
        en, ru = FINDINGS[number](_read(folder, number, "scores"), folder)
    except (KeyError, TypeError, OSError, ValueError, OverflowError) as error:
        raise ValueError(f"Invalid experiment {number} results: {error}") from error
    return en, re.sub(r"(?<=\d)\.(?=\d)", ",", ru)
