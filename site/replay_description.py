"""Bind one primary metric and optional secondary metrics to recorded columns."""

import ast
import json
import re

from replay_measure import canonical_condition, canonical_measure
from replay_measure import measure, measure_field, select_rows
from replay_prose import prose_measure


def _recorded_fields(rows):
    fields = set()
    arrays = set()

    def collect(obj, prefix="", depth=0):
        for name, value in obj.items():
            path = prefix + name
            if isinstance(value, dict):
                if depth < 11:
                    collect(value, path + ".", depth + 1)
            elif not prefix and isinstance(value, list):
                arrays.add(name)
                for item in value:
                    if isinstance(item, dict):
                        collect(item, path + ".", 1)
            else:
                fields.add(path)

    for row in rows:
        collect(row)
    return fields, arrays


def _formula(text):
    """Accept a formula with an optional label, row filter and group columns."""
    text = re.sub(r"^\w+ *=(?!=) *", "", text)
    # Split suffixes outside quoted values and field names only.
    plan = {}
    delimiters = re.finditer(r"""'[^']*'|"[^"]*"| (where|by) """, text, re.I)
    for match in reversed(list(delimiters)):
        if not match[1]:
            continue
        key = match[1].lower()
        tail = text[match.end() :]
        text = text[: match.start()]
        if key == "by" and not plan:
            plan["group_by"] = [s.strip() for s in tail.split(",")]
        elif key == "where" and "where" not in plan:
            plan["where"] = tail
        else:
            raise ValueError("Expected a formula, then optional where and by clauses")
    plan["expression"] = text
    return plan


def _measurement_plan(body, fields, arrays):
    prose = prose_measure(body, fields)
    if re.fullmatch(r"\x60[^\x60]+\x60", body):
        body = body[1:-1]
    plan = prose or _formula(body)
    plan["expression"] = canonical_measure(plan["expression"])
    # A reference to samples.latency in a list of objects explicitly measures
    # events. Never join two event streams or expand on a group/filter alone.
    tree = ast.parse(plan["expression"], mode="eval")
    streams = {
        node.args[0].value.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and node.func.id == "field"
        and "." in node.args[0].value
    } & arrays
    if len(streams) > 1:
        raise ValueError("Cannot combine multiple event arrays")
    if streams:
        plan["events"] = streams.pop()
    if "where" in plan:
        plan["where"] = canonical_condition(plan["where"])
    keys = plan.get("group_by", [])
    if (
        len(keys) > 4
        or len(set(keys)) != len(keys)
        or any(k not in fields or not re.fullmatch(r"[\w. -]{1,80}", k) for k in keys)
    ):
        raise ValueError("Invalid or ambiguous grouping columns")
    return plan


def _calculate_measure(rows, plan):
    records = len(rows)
    if key := plan.get("events"):
        expanded = []
        cells = 0
        for row in rows:
            events = row.get(key)
            if (
                not isinstance(events, list)
                or not events
                or len(expanded) + len(events) > 250_000
                or cells + len(row) * len(events) > 2_000_000
                or not all(isinstance(event, dict) for event in events)
            ):
                raise ValueError(f"Expected a nonempty array of objects in {key}")
            cells += len(row) * len(events)
            expanded.extend({**row, key: event} for event in events)
        rows = expanded
    cohort = select_rows(rows, plan["where"]) if "where" in plan else rows
    expression = plan["expression"]
    result = {
        "calculation": plan,
        "total": {
            "records": records,
            "included": len(cohort),
            "value": measure(cohort, expression),
        },
        "groups": [],
    }
    if "events" in plan:
        result["total"]["events"] = len(rows)
    if keys := plan.get("group_by"):
        buckets = {}
        kinds = {}
        for row in cohort:
            labels = {k: measure_field(row, k) for k in keys}
            for k, value in labels.items():
                kind = type(value)
                if kinds.setdefault(k, kind) is not kind:
                    raise ValueError(f"Inconsistent types for grouping column: {k}")
            key = json.dumps(labels, sort_keys=True)
            buckets.setdefault(key, []).append(row)
            if len(buckets) > 1000:
                raise ValueError("Too many measurement groups")
        for key, bucket in sorted(buckets.items()):
            result["groups"].append(
                {
                    "by": json.loads(key),
                    "records": len(bucket),
                    "value": measure(bucket, expression),
                }
            )
    return result


def _metric_label(expression):
    labels = {
        "mean": ("Mean", "Среднее значение"),
        "median": ("Median", "Медиана"),
        "min": ("Minimum", "Минимум"),
        "max": ("Maximum", "Максимум"),
        "sum": ("Sum of", "Сумма"),
        "distinct": ("Distinct values of", "Уникальных значений"),
    }
    simple = re.fullmatch(r"(\w+)\((\w+|field\('[\w. -]+'\))\)", expression)
    if simple and simple[1] in labels:
        a, b = labels[simple[1]]
        return f"{a} {simple[2]}", f"{b} {simple[2]}"
    node = ast.parse(expression, mode="eval").body
    percent = (
        isinstance(node, ast.BinOp)
        and expression.startswith("100 * rate(")
        and isinstance(node.op, ast.Mult)
        and isinstance(node.left, ast.Constant)
    )
    if percent:
        node = node.right
    if isinstance(node, ast.Call) and node.func.id == "quantile":
        label = f"p{100 * node.args[1].value:g} {ast.unparse(node.args[0])}"
        return label, f"Перцентиль {label}"
    if isinstance(node, ast.Call) and node.func.id == "rate":
        a, b = ("Percentage", "Процент") if percent else ("Share", "Доля")
        condition = ast.unparse(node.args[0])
        return (
            f"{a} of observations matching {condition}",
            f"{b} наблюдений с условием {condition}",
        )
    return f"Metric {expression}", f"Метрика {expression}"


def _measurement_finding(result):
    """Keep indexes short. Full precision and every group stay in the sidecar."""
    plan = result["calculation"]
    expression = plan["expression"]
    en, ru = _metric_label(expression)
    unit = "%" if en.startswith("Percentage") else ""
    number = f"{result['total']['value']:.8g}{unit}"
    if "where" in plan:
        en += f" where {plan['where']}"
        ru += f" при условии {plan['where']}"
    details = f"n = {result['total']['included']}"
    en += f" was {number} ({details})."
    ru += f" — {number} ({details})."
    groups = result["groups"]
    if len(groups) > 1:
        values = [g["value"] for g in groups]
        by = ", ".join(plan["group_by"])
        if min(values) == max(values):
            en += f" All {len(groups)} groups ({by}) had the same value."
            ru += f" Во всех группах ({len(groups)}, {by}) значение одинаково."
        else:
            summary = f"{min(values):.8g}{unit}–{max(values):.8g}{unit}"
            en += f" Range across {len(groups)} groups ({by}) — {summary}."
            ru += f" Диапазон по группам ({len(groups)}, {by}) — {summary}."

    def plain(text, lt, gt):
        text = re.sub(r"field\('([\w.]+)'\)", r"\1", text)
        text = text.replace("==", "=").replace("!=", "≠")
        return (
            text.replace("<=", "≤").replace(">=", "≥").replace("<", lt).replace(">", gt)
        )

    operators = {"and": "и", "or": "или", "not": "не"}
    ru = re.sub(
        r"'[^']*'|\b(?:and|or|not)\b",
        lambda match: operators.get(match[0], match[0]),
        ru,
    )
    return {"en": plain(en, "below", "above"), "ru": plain(ru, "меньше", "больше")}


def described_metrics(rows, statements):
    fields, arrays = _recorded_fields(rows)
    plans = {"primary": [], "secondary": []}
    for source, role, body in statements:
        try:
            plan = _measurement_plan(body, fields, arrays)
        except ValueError as exc:
            raise ValueError(
                f"Cannot resolve {role} metric in {source}: {body!r}. {exc}"
            ) from exc
        for other in plans[role]:
            if other["calculation"] == plan:
                if source not in other["sources"]:
                    other["sources"].append(source)
                break
        else:
            plans[role].append({"calculation": plan, "sources": [source]})
    if len(plans["primary"]) != 1 or len(plans["secondary"]) > 7:
        raise ValueError(
            "Expected one unambiguous primary metric and up to seven secondary metrics"
        )
    result = plans["primary"][0]
    for item in [result, *plans["secondary"]]:
        try:
            item.update(_calculate_measure(rows, item["calculation"]))
        except ValueError as exc:
            raise ValueError(
                f"Cannot compute {item['calculation']} from {item['sources']}: {exc}"
            ) from exc
    result["metric"] = "described"
    result["secondary"] = plans["secondary"]
    result["finding"] = _measurement_finding(result)
    return result
