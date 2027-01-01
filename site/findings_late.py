"""Bilingual headlines from the protocol comparisons replayed by labs 020–028."""

import json
import math
from pathlib import Path

_SUFFIX = {"020": "comparisons", "021": "summary", "022": "curves"}
_GLM = dict(left="glm-5.3-flash", right="glm-5.3", size=20, mode="full")


def _record(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("Duplicate field in experiment results")
    return row


def _float(raw):
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError("Non-finite experiment result")
    return value


def _one(rows, **filters):
    matches = [r for r in rows if all(r.get(k) == v for k, v in filters.items())]
    if len(matches) != 1:
        raise ValueError(f"Expected one result for {filters}, got {len(matches)}")
    return matches[0]


def _count(row, key):
    value = row.get(key)
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid count for {key}")
    return value


def _total(a, b, key="splits"):
    total = _count(a, key)
    if not total or total != _count(b, key):
        raise ValueError(f"Inconsistent denominator for {key}")
    return total


def _value(row, key, upper=1):
    value = row.get(key)
    if type(value) not in (int, float) or not 0 <= value <= upper:
        raise ValueError(f"Out-of-range {key}")
    return value


def _pct(row, key):
    return f"{_value(row, key):.2%}"


def _copy(en, ru, *values):
    return en.format(*values), ru.format(*(str(v).replace(".", ",") for v in values))


def _trust(rows):
    penalty = _one(rows, omit="none", arm="plain256", parser="strict", penalty=40)
    repeated = _one(rows, omit="none", arm="repeat", parser="strict", penalty=8)

    def pairs(row):
        return sum(
            _count(row, k)
            for k in ("reversed", "same", "tied_both", "new_tie", "split_tie")
        )

    n = pairs(penalty)
    if not n or n != pairs(repeated):
        raise ValueError("Inconsistent number of model pairs")
    return _copy(
        "Raising the cost of a failed response from 8 to 40 reversed the ranking in {0} of {1} model pairs. Repeating the requests reversed {2} of {1}.",
        "При увеличении штрафа за сбой с 8 до 40 модели поменялись местами в {0} из {1} пар. При повторе запросов — в {2} из {1}.",
        penalty["reversed"],
        n,
        repeated["reversed"],
    )


def _selection(rows):
    fallback = _one(rows, environment="no_fallback")
    scarce = _one(rows, environment="scarce")
    splits = _total(fallback, scarce)
    changed = _count(fallback, "changed_sets")
    if changed > splits:
        raise ValueError("More changed recommendations than splits")
    cost = _count(scarce, "verify_cost")
    upper = max(
        _count(scarce, k) for k in ("wrong_cost", "invalid_cost", "verify_cost")
    )
    return _copy(
        "Removing automatic checks changed the recommendation in {0} of {1} splits. With checks costing {2}, mean loss was {3} for the original selection rule and {4} for the adapted rule.",
        "Отмена автоматической проверки изменила выбор в {0} из {1} разбиений. При цене проверки {2} средние потери составили {3} по исходному правилу выбора и {4} по адаптированному.",
        changed,
        splits,
        cost,
        f"{_value(scarce, 'reference_loss', upper):.2f}",
        f"{_value(scarce, 'matched_loss', upper):.2f}",
    )


def _size(rows):
    original = _one(rows, size=96, mode="original")
    rotated = _one(rows, size=96, mode="rotated")
    return _copy(
        "Across {0} splits, 96 tests picked a model within one answer of the best on 32 other defects {1} of the time in the original answer order and {2} in the rotated order.",
        "На {0} разбиениях модель, выбранная по 96 тестам, отставала от лидера на 32 других задачах максимум на один ответ в {1} случаев при исходном порядке вариантов и в {2} при сдвиге.",
        _total(original, rotated),
        _pct(original, "near"),
        _pct(rotated, "near"),
    )


def _difficulty(rows):
    def rates(mode):
        selection = dict(size=20, mode=mode, holdout=32, reference_size=20)
        hard = _one(rows, policy="hard", **selection)
        random = _one(rows, policy="random", **selection)
        return _total(hard, random), _pct(hard, "near"), _pct(random, "near")

    n, hard, random = rates("primary")
    repeat_n, hard2, random2 = rates("repeat")
    if n != repeat_n:
        raise ValueError("Different sample sizes across orders")
    return _copy(
        "Across {0} splits, 20 hard vs 20 random questions picked a model within one hit of the best on 32 held-out tasks {1} vs {2} of the time. Reordering answers gave {3} vs {4}.",
        "На {0} разбиениях модель выбирали по 20 сложным или 20 случайным вопросам. На 32 контрольных задачах она уступала лидеру максимум один ответ в {1} и {2} случаев, а при смене порядка вариантов — в {3} и {4}.",
        n,
        hard,
        random,
        hard2,
        random2,
    )


def _curation(rows):
    hard = _one(rows, size=20, mode="mean", policy="hard")
    random = _one(rows, size=20, mode="mean", policy="random")
    return _copy(
        "Across {0} splits, the 20 hardest questions for local models picked a cloud model within four hits of the best on 128 held-out calls {1} of the time. A random set of 20 did so {2} of the time.",
        "На {0} разбиениях облачную модель выбирали по 20 самым сложным для локальных моделей вопросам. За 128 контрольных вызовов она отставала от лидера максимум на четыре ответа в {1} случаев, а при выборе по 20 случайным вопросам — в {2}.",
        _total(hard, random, "seeds"),
        _pct(hard, "near"),
        _pct(random, "near"),
    )


def _duels(rows):
    primary = dict(left="gpt-6-luna", right="glm-5.3-flash", size=20, mode="mean")
    hard = _one(rows, policy="hard", **primary)
    random = _one(rows, policy="random", **primary)
    for row in (hard, random):
        if not math.isclose(
            sum(_value(row, key) for key in ("correct", "tie", "reversed")),
            1,
            abs_tol=2e-9,
        ):
            raise ValueError("Inconsistent duel outcomes")
    return _copy(
        "In {0} trials with a held-out winner between Luna and Flash, 20 random questions yielded {1} ties and {2} wrong picks. With 20 hard questions the rates were {3} and {4}.",
        "В {0} сравнениях Luna и Flash с победителем на контрольных задачах 20 случайных вопросов дали {1} ничьих и {2} ошибочных прогнозов. Для 20 сложных вопросов доли составили {3} и {4}.",
        _total(random, hard, "decisive"),
        _pct(random, "tie"),
        _pct(random, "reversed"),
        _pct(hard, "tie"),
        _pct(hard, "reversed"),
    )


def _abstain(rows):
    pooled = _one(rows, **_GLM, policy="hard", rule="pooled")
    three = _one(rows, **_GLM, policy="hard", rule="three")
    return _copy(
        "On {0} decisive GLM splits, pooling 20 hard questions over four orders gave {1} coverage and {2} errors among picks. Requiring three order wins gave {3} coverage and {4} errors.",
        "На {0} разбиениях без ничьей между моделями GLM тест из 20 сложных вопросов в четырёх порядках дал {1} охвата при {2} ошибок среди рекомендаций. При условии победы в трёх порядках — {3} и {4}.",
        _total(pooled, three, "decisive"),
        _pct(pooled, "coverage"),
        _pct(pooled, "risk"),
        _pct(three, "coverage"),
        _pct(three, "risk"),
    )


def _bias(rows):
    equal = _one(rows, **_GLM, policy="tilted")
    weighted = _one(rows, **_GLM, policy="weighted")
    return _copy(
        "Over {0} splits, mean absolute error in the GLM gap was {1} percentage points with equal weights and {2} after reweighting the same 20 questions. Held-out winner scores were {3} and {4}.",
        "На {0} разбиениях средняя абсолютная ошибка оценки разрыва в точности двух GLM составила {1} п. п. при равных весах и {2} п. п. после поправки весов тех же 20 вопросов. Оценки прогноза победителя на контрольных задачах — {3} и {4}.",
        _total(equal, weighted),
        f"{_value(equal, 'mae_pp', 200):.3f}",
        f"{_value(weighted, 'mae_pp', 200):.3f}",
        _pct(equal, "accuracy"),
        _pct(weighted, "accuracy"),
    )


def _prior(rows):
    candidates = ["gpt-6-luna", "gpt-6.2-sol", "glm-5.3-flash", "glm-5.3"]
    prior = _one(rows, candidates=candidates, size=20, policy="prior")
    weighted = _one(rows, candidates=candidates, size=20, policy="weighted")
    splits = _total(prior, weighted)
    changes = sum(_count(weighted, k) for k in ("better", "worse", "flat"))
    if changes > splits:
        raise ValueError("More switches than splits")
    return _copy(
        "Mean held-out accuracy was {0} for the historical pick and {1} for a weighted 20-question test. The test changed the pick in {2} of {3} splits and improved accuracy in {4}.",
        "Средняя точность на контрольных задачах составила {0} при выборе по прошлым результатам и {1} при выборе по взвешенному тесту из 20 вопросов. Тест изменил выбор в {2} из {3} разбиений и повысил точность в {4}.",
        _pct(prior, "accuracy"),
        _pct(weighted, "accuracy"),
        changes,
        splits,
        weighted["better"],
    )


_FINDINGS = {
    "020": _trust,
    "021": _selection,
    "022": _size,
    "023": _difficulty,
    "024": _curation,
    "025": _duels,
    "026": _abstain,
    "027": _bias,
    "028": _prior,
}


def finding(number: str, folder: Path) -> tuple[str, str]:
    """Use only regenerated public aggregates, never raw completions."""
    if number not in _FINDINGS:
        raise ValueError(f"Unknown experiment {number}")
    path = folder / f"experiment{number}-{_SUFFIX.get(number, 'results')}.jsonl"
    if path.is_symlink():
        raise ValueError(f"Unexpected symlink {path}")
    rows = [
        json.loads(
            line, object_pairs_hook=_record, parse_float=_float, parse_constant=_float
        )
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    if not rows or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"Invalid experiment results at {path}")
    return _FINDINGS[number](rows)
