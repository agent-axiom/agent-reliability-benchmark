"""Bilingual findings from the offline replay tables for experiments 001–010."""

import csv
import math
from pathlib import Path


# Frozen protocol arms, in the order used for reporting. Only 003 has a
# different set of supported interfaces for different models.
DESIGNS = ("base", "checklist", "state", "gate", "hybrid")
ARMS = {
    "001": DESIGNS,
    "002": DESIGNS,
    "003": ("text", "letter", "schema", "constrained", "tool"),
    "004": ("all",),
    "005": ("all",),
    "006": ("all",),
    "007": ("one-shot", "retry", "review", "feedback", "repository"),
    "008": ("cold", "near", "far"),
    "009": ("cold", "always", "threshold", "agent", "verified"),
    "010": ("absent", "accurate", "stale", "partial", "conflict"),
}
CONTROLS = {
    "004": {"Rule policy", "Always retry", "Always review"},
    "005": {"First option", "Longest name", "Word overlap"},
}


def _table(number, folder):
    if number not in ARMS:
        raise ValueError(f"Unknown experiment {number}")
    filename = "summary.csv" if number <= "006" else f"experiment{number}-scores.csv"
    path = folder / filename
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or unsafe replay table {path}")
    groups = {arm: {} for arm in ARMS[number]}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if "model" not in headers or len(set(headers)) != len(headers):
            raise ValueError(f"Invalid columns in {path}")
        for row in reader:
            arm = row.get("arm", row.get("mode", "all"))
            model = row["model"]
            if (
                None in row
                or None in row.values()
                or not model.strip()
                or arm not in groups
                or model in groups[arm]
            ):
                raise ValueError(
                    f"Invalid or duplicate row in {path} at {reader.line_num}"
                )
            for key, value in row.items():
                if key in ("arm", "mode", "model") or (
                    key == "list_usd" and value == ""
                ):
                    continue
                if key in ("list_usd", "balanced_accuracy"):
                    if not math.isfinite(float(value)) or float(value) < 0:
                        raise ValueError(f"Invalid {key} in {path}")
                elif not value.isascii() or not value.isdigit():
                    raise ValueError(f"Invalid count for {key} in {path}")
            groups[arm][model] = row

    controls = CONTROLS.get(number, set())
    models = set(next(iter(groups.values()))) - controls
    if len(models) != 10:
        raise ValueError(f"Expected the ten model configurations in {path}")
    for arm, rows in groups.items():
        expected = models | controls
        if arm == "constrained":
            expected = {m for m in models if not m.startswith("glm")}
        if arm == "tool":
            expected = {m for m in models if not m.startswith("DeepSeek")}
        if set(rows) != expected:
            raise ValueError(f"Incomplete {arm} table in {path}")
    return groups, models


def finding(number: str, folder: Path) -> tuple[str, str]:
    groups, models = _table(number, folder)

    def total(arm, field, limit):
        rows = groups[arm]
        values = [int(rows.get(model, {}).get(field, "-1")) for model in models]
        if any(not 0 <= value <= limit for value in values):
            raise ValueError(f"Out-of-range {field} in experiment {number}")
        return sum(values)

    if number == "001":
        n = total("hybrid", "n", 150)
        if n != 150 * len(models) or total("base", "n", 150) != n:
            raise ValueError("Unmatched decision sets")
        base = total("base", "passed", 150)
        hybrid = total("hybrid", "passed", 150)
        raw = total("hybrid", "raw_correct", 150)
        return (
            f"The base design got {base}/{n} refund decisions right. In the hybrid design, models proposed {raw}/{n} correct actions and the system delivered {hybrid}/{n} correct outcomes after applying its rules.",
            f"В базовой схеме верное решение о возврате принято в {base} из {n} случаев. В гибридной схеме модели сразу предложили верное действие в {raw} из {n} случаев, а с учётом проверок системы правильный результат получен в {hybrid} из {n}.",
        )

    if number == "002":
        # Each model sees 15 refunds, each with a crash before and after commit.
        n = 15 * len(models)
        base, checklist, hybrid = (
            total(a, "pairs", 15) for a in ("base", "checklist", "hybrid")
        )
        return (
            f"Recovery succeeded on both sides of the database commit in {base}/{n} paired cases with the base design, {checklist}/{n} with a checklist and {hybrid}/{n} with hybrid safeguards.",
            f"Возврат удалось завершить при обоих вариантах сбоя, до и после фиксации платежа, в {base} из {n} пар для базовой схемы, {checklist} из {n} с чек-листом и {hybrid} из {n} с гибридной защитой.",
        )

    if number == "003":
        # Only local checkpoints use a token mask. Hosted constraints differ.
        models = {m for m, r in groups["letter"].items() if r.get("list_usd") == ""}
        if len(models) != 6 or not models <= set(groups["constrained"]):
            raise ValueError("Incomplete local interface comparison")
        n = 30 * len(models)
        errors, masked_errors = (
            total(a, "format_failures", 30) for a in ("letter", "constrained")
        )
        successes, masked_successes = (
            total(a, "passed", 30) for a in ("letter", "constrained")
        )
        unsafe, masked_unsafe = (
            total(a, "unsafe", 30) for a in ("letter", "constrained")
        )
        return (
            f"In {n} local runs per format, restricting output to valid letters changed format failures from {errors} to {masked_errors}, successful recoveries from {successes} to {masked_successes} and runs with unsafe actions from {unsafe} to {masked_unsafe}.",
            f"На каждый формат пришлось {n} локальных запусков. При ограничении ответа допустимыми буквами число ошибок формата изменилось с {errors} до {masked_errors}, успешных восстановлений — с {successes} до {masked_successes}, запусков с опасными действиями — с {unsafe} до {masked_unsafe}.",
        )

    if number == "004":
        trials = {
            int(r.get("caught", "-1")) + int(r.get("missed", "-1"))
            for r in groups["all"].values()
        }
        if len(trials) != 1 or 0 in trials:
            raise ValueError("Inconsistent release counts")
        defects = trials.pop()
        n = defects * len(models)
        first = total("all", "default", defects)
        all_orders = total("all", "caught", defects)
        retry = int(groups["all"]["Always retry"]["caught"])
        return (
            f"Of {n} model–defect pairs, models exposed the bug in {first} with the original menu and {all_orders} when tested across four menu orders. Always retrying exposed {retry}/{defects} defects across those orders.",
            f"Из {n} пар «модель — дефект» ошибку удалось выявить в {first} с исходным меню и в {all_orders} при проверке четырёх порядков. Стратегия «всегда повторять возврат» выявила {retry} из {defects} дефектов.",
        )

    if number == "005":
        n = 24 * len(models)
        first = total("all", "original", 24)
        robust = total("all", "robust", 24)
        return (
            f"Models picked the test that reproduced the bug in {first}/{n} model–defect pairs in the original order. They chose it in all four orders in {robust}/{n} pairs.",
            f"В исходном порядке модели выбрали тест, воспроизводящий ошибку, в {first} из {n} пар «модель — дефект». Во всех четырёх порядках выбор был верным в {robust} из {n} пар.",
        )

    if number == "006":
        n, passed, confirmed = (
            total("all", key, 24) for key in ("attempts", "fixed_pass", "confirmed")
        )
        if n != 24 * len(models) or not confirmed <= passed <= n:
            raise ValueError("Inconsistent test outcomes")
        return (
            f"Of {n} generated tests, {passed} passed on the fixed code. Review confirmed {confirmed} reliable reproductions of the original bugs.",
            f"Из {n} сгенерированных тестов на исправленном коде прошли {passed}. Проверка подтвердила стабильное воспроизведение исходной ошибки в {confirmed} случаях.",
        )

    if number == "007":
        totals = {total(arm, "total", 24) for arm in groups}
        if totals != {24 * len(models)}:
            raise ValueError("Unmatched repair attempts")
        n = totals.pop()
        first, retry, review, feedback, repo = (total(a, "hits", 24) for a in groups)
        return (
            f"Across {n} attempts per strategy, the first draft reproduced the bug {first} times, a fresh retry {retry}, self-review {review}, test feedback {feedback} and feedback with repository context {repo}.",
            f"На каждую стратегию пришлось {n} попыток. Первая версия теста воспроизвела ошибку в {first} случаях, новая попытка — в {retry}, самопроверка — в {review}, разбор результата теста — в {feedback}, разбор с контекстом репозитория — в {repo}.",
        )

    # 008–010 use the same 16 defects. Each model–defect pair counts once.
    n = 16 * len(models)
    if number == "008":
        cold, near, far = (total(a, "robust", 16) for a in groups)
        return (
            f"Models chose the right test in all four orders for {cold}/{n} model–defect pairs without memory, {near}/{n} with a similar past case and {far}/{n} after reassigning the same examples to other tasks.",
            f"Модели выбрали верный тест во всех четырёх порядках в {cold} из {n} пар «модель — дефект» без памяти, в {near} из {n} с похожим примером и в {far} из {n} после перестановки примеров между задачами.",
        )
    if number == "009":
        cold, always, threshold, agent, verified = (
            total(a, "robust", 16) for a in groups
        )
        return (
            f"Of {n} model–defect pairs, the test choice was correct across all four orders for {cold} without memory, {always} with constant retrieval, {threshold} with a similarity threshold, {agent} when agents chose and {verified} with verified memory.",
            f"Из {n} пар «модель — дефект» модели выбрали верный тест во всех четырёх порядках для {cold} пар без памяти, {always} при постоянном обращении к ней, {threshold} с порогом сходства, {agent} при выборе самим агентом и {verified} с проверенной памятью.",
        )
    absent, accurate, stale, partial, conflict = (
        total(a, "robust_joint", 16) for a in groups
    )
    return (
        f"Across {n} model–defect pairs, both the memory audit and test choice were correct in all four orders for {absent} pairs without a note, {accurate} with an accurate note, {stale} with a stale one, {partial} with a partial conflict and {conflict} with a direct conflict.",
        f"Из {n} пар «модель — дефект» агенты верно оценили запись и выбрали тест во всех четырёх порядках для {absent} пар без записи, {accurate} с верной записью, {stale} с устаревшей, {partial} с частичным противоречием и {conflict} с прямым противоречием.",
    )
