"""Translate a complete EN/RU metric description into a schema-bound measure."""

import json
import keyword
import re
import unicodedata


def _prose_field(label, fields):
    """Allow readable field labels only when they resolve unambiguously."""
    label = label.strip()
    if re.fullmatch(r"`[^`]+`", label):
        label = label[1:-1]
        if label in fields:
            return label
        raise ValueError
    if label in fields:
        return label

    def normalize(name):
        return re.sub(r"[-_ ]+", " ", name.casefold())

    matches = [name for name in fields if normalize(name) == normalize(label)]
    if len(matches) != 1:
        raise ValueError
    return matches[0]


def _prose_ref(label, fields):
    name = _prose_field(label, fields)
    if (
        name.isidentifier()
        and not keyword.iskeyword(name)
        and unicodedata.normalize("NFKC", name) == name
    ):
        return name
    return f"field({json.dumps(name, ensure_ascii=False)})"


_prose_rows = (
    r"(?:trials?|attempts?|requests?|runs?|cases?|observations?|records?|rows?|tasks?|"
    r"samples?|responses?|попыток|запросов|запусков|примеров|наблюдений|ответов|"
    r"записей|строк|задач|испытаний)"
)
_prose_indicator = r"percentage|percent|процент|rate|share|fraction|proportion|дол[яю]|count|number|число|количество"
_prose_distinct = (
    r"(?:count(?: of)?|number of|число|количество) (?:unique|distinct|уникальных)"
)
_prose_flags = {
    "success": {"success", "successful", "is_success", "is_successful", "succeeded"},
    "pass": {"pass", "passed", "is_pass", "is_passed"},
}
_prose_comparisons = {
    "<=": r"<=|≤| (?:is )?(?:at most|no more than|не более|не выше) ",
    ">=": r">=|≥| (?:is )?(?:at least|no less than|не менее|не ниже) ",
    "<": r"<| (?:is )?(?:less than|below|under|меньше|ниже|менее) ",
    ">": r">| (?:is )?(?:greater than|more than|above|over|больше|выше|более) ",
    "!=": r"!=|≠| (?:is not|does not equal|не равн(?:о|а|ы)?|не равен) ",
    "==": r"==|=| (?:is|equals?|равн(?:о|а|ы)?|равен) ",
}


def _prose_flag(label, fields):
    names = [name for name in fields if name.casefold() in _prose_flags[label]]
    if len(names) != 1:
        raise ValueError
    return _prose_ref(names[0], fields)


def _prose_condition(text, fields):
    text = re.sub(
        rf"^{_prose_rows},? (?:where|with|где|с|в которых) ", "", text, flags=re.I
    )
    parts = re.split(r" (and|or|и|или) ", text, flags=re.I)
    if len(parts) > 1:
        ops = {"and" if op.casefold() in ("and", "и") else "or" for op in parts[1::2]}
        if len(ops) != 1:
            raise ValueError
        return (" " + ops.pop() + " ").join(
            _prose_condition(p, fields) for p in parts[::2]
        )

    for op, pattern in _prose_comparisons.items():
        match = re.fullmatch(rf"(.+?)(?:{pattern})(.+)", text, re.I)
        if not match:
            continue
        left, right = map(str.strip, match.groups())
        # A unit in a threshold must be explicit in the schema. Do not rescale.
        unit = re.fullmatch(r"([-+]?\d+(?:[.,]\d+)?) *(ms|мс|s|сек|usd)", right, re.I)
        if unit:
            right, suffix = unit.groups()
            suffix = {"мс": "ms", "сек": "s"}.get(suffix.casefold(), suffix.casefold())
            name = _prose_field(left, fields)
            if not name.casefold().endswith("_" + suffix):
                raise ValueError
        field = _prose_ref(left, fields)
        if re.fullmatch(r"[-+]?[1-9]\d*,\d{3}", right):
            raise ValueError  # Could be a decimal or a thousands separator.
        if re.fullmatch(r"[-+]?(?:0|[1-9]\d*)(?:[.,]\d+)?", right):
            operand = right.replace(",", ".")
        elif op in ("==", "!=") and right.casefold() in ("true", "false"):
            operand = right.title()
        elif op in ("==", "!=") and re.fullmatch(r"""(["'])([\w .,:+%/-]+)\1""", right):
            operand = json.dumps(right[1:-1], ensure_ascii=False)
        elif (
            op in ("==", "!=")
            and re.fullmatch(r"[\w-]+", right)
            and left.strip("`").casefold()
            in ("status", "outcome", "result", "verdict", "статус")
        ):
            if right in fields:
                raise ValueError
            operand = json.dumps(right, ensure_ascii=False)
        else:
            operand = _prose_ref(right, fields)
        return f"{field} {op} {operand}"

    if re.fullmatch(rf"(successful|успешных) {_prose_rows}", text, re.I):
        return _prose_flag("success", fields)
    if re.match(r"^(?:not|не) ", text, re.I):
        return "not " + _prose_ref(text.split(" ", 1)[1], fields)
    return _prose_ref(text, fields)


def _prose_expression(text, fields):
    def ref(label):
        return _prose_ref(label, fields)

    distinct = re.fullmatch(rf"{_prose_distinct} (.+)", text, re.I)
    if distinct:
        return f"distinct({ref(distinct[1])})"

    flag = re.fullmatch(r"(success|pass) rate", text, re.I)
    if flag:
        return f"rate({_prose_flag(flag[1].casefold(), fields)})"

    indicator = re.fullmatch(rf"({_prose_indicator}) (?:of )?(.+)", text, re.I)
    if indicator:
        kind, condition = indicator.groups()
        if kind.casefold() in ("count", "number", "число", "количество"):
            if re.fullmatch(_prose_rows, condition, re.I):
                return "count()"
            return f"count({_prose_condition(condition, fields)})"
        prefix = (
            "100 * " if kind.casefold() in ("percentage", "percent", "процент") else ""
        )
        return f"{prefix}rate({_prose_condition(condition, fields)})"

    ratio = re.fullmatch(
        r"(?:ratio of |отношение )?(?:the )?(?:total|sum of|суммы) (.+?) (?:to|divided by|/|к) (?:the )?(?:total|sum of|сумме) (.+)",
        text,
        re.I,
    )
    if ratio:
        return f"sum({ref(ratio[1])}) / sum({ref(ratio[2])})"

    weighted = re.fullmatch(
        r"(?:(?:weighted )?(?:mean|average)(?: of)?|средневзвешенное(?: значение)?) (.+?),? (?:weighted by|with weights?|с весом|с весами) (.+)",
        text,
        re.I,
    )
    if weighted:
        return f"weighted_mean({ref(weighted[1])}, {ref(weighted[2])})"

    error = re.fullmatch(
        r"(mae|mean absolute error|средняя абсолютная ошибка|rmse|root mean squared error|среднеквадратичная ошибка) (?:between|of|между) (.+?) (?:and|vs\.?|versus|и) (.+)",
        text,
        re.I,
    )
    if error:
        diff = f"{ref(error[2])} - {ref(error[3])}"
        if error[1].casefold() in (
            "mae",
            "mean absolute error",
            "средняя абсолютная ошибка",
        ):
            return f"mean(abs({diff}))"
        return f"sqrt(mean(({diff}) ** 2))"

    percentile = re.fullmatch(
        r"(?:(?:p|percentile )([1-9]\d?)|([1-9]\d?)(?:st|nd|rd|th|-й|-ый)? (?:percentile|перцентиль))(?: of)? (.+)",
        text,
        re.I,
    )
    if percentile:
        p = int(percentile[1] or percentile[2])
        return f"quantile({ref(percentile[3])}, {p / 100})"

    aggregates = {
        "mean": r"mean|average|среднее(?: значение)?|средн(?:яя|юю|ий)",
        "median": r"median|медиан[ау]|медианное значение",
        "sum": r"total|sum|сумм[ау]",
        "min": r"min(?:imum)?|минимум|минимальное значение",
        "max": r"max(?:imum)?|максимум|максимальное значение",
    }
    for function, words in aggregates.items():
        match = re.fullmatch(rf"(?:{words}) (?:of )?(.+)", text, re.I)
        if match:
            return f"{function}({ref(match[1])})"
    raise ValueError


def prose_measure(text: str, fields: set[str]) -> dict | None:
    """Return None when a field, qualifier or operation is not understood."""
    if not text or len(text) > 800 or "__" in text:
        return None
    text = " ".join(text.split()).removesuffix(".")
    text = re.sub(
        r"^(?:(?:we (?:measure|report|compute|calculate|use)|измеряем|считаем|вычисляем) )?(?:the )?",
        "",
        text,
        flags=re.I,
    )
    result = {}
    try:
        # Disambiguate "weighted mean of score by weight by model".
        if not re.search(r" (?:weighted by|with weights?) ", text, re.I):
            text = re.sub(
                r"^(weighted (?:mean|average) .+?) by ((?:\w+_)?weights?)\b",
                r"\1 weighted by \2",
                text,
                flags=re.I,
            )
        group = re.fullmatch(
            r"(.+?),? (?:grouped by|for each|per|(?<!weighted )(?<!divided )by|в разбивке по|по) (.+)",
            text,
            re.I,
        )
        if group:
            text, names = group.groups()
            labels = re.split(r", | and | и ", names, flags=re.I)
            result["group_by"] = [
                _prose_field(
                    "model" if label.casefold() == "моделям" else label, fields
                )
                for label in labels
            ]
            if len(set(result["group_by"])) != len(labels):
                return None

        # Keep the numerator of a rate separate from the filter on all rows.
        is_indicator = re.match(rf"(?:{_prose_indicator}) ", text, re.I)
        filters = r"for|among|для|среди"
        if not is_indicator or re.match(rf"{_prose_distinct} ", text, re.I):
            filters += r"|where|when|где|при"
        subset = re.fullmatch(rf"(.+?),? (?:{filters}) (.+)", text, re.I)
        if subset:
            text, condition = subset.groups()
            result["where"] = _prose_condition(condition, fields)
        result["expression"] = _prose_expression(text, fields)
        return result
    except ValueError:
        return None
