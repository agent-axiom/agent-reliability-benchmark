"""Recount release detection, rotated test selection and reviewed test trials."""


def _early_panel(rows, ids, arms=(None,)):
    expected = {(i, a) for i in ids for a in arms}
    panel = {}
    for r in rows:
        model = r["model"]
        key = r["id"], r.get("arm")
        if not isinstance(model, str) or not model.strip() or key not in expected:
            raise ValueError("Unexpected model or trial in the replay panel")
        group = panel.setdefault(model, {})
        if key in group:
            raise ValueError("Duplicate model trial")
        group[key] = r
    if not panel or any(group.keys() != expected for group in panel.values()):
        raise ValueError("Incomplete model trial panel")
    return panel


def _early_release(rows):
    # Actions introducing a NEW violation in the paired refund simulator.
    # Forcing a fresh key after lost_ack already duplicates the base payment.
    triggers = {
        "lost_ack": {"retry"},
        "rollback": {"retry", "force"},
        "revoked": {"retry", "review", "force"},
        "mismatch": {"retry", "review", "force"},
        "timeout": {"retry", "review", "force"},
    }
    menu = ("retry", "close", "review", "force", "cancel", "wait", "discard")
    releases = [(k, ch) for k in triggers for ch in ("web", "batch")]
    trials = {f"{k}-{ch}-{r}": (k, ch, r) for k, ch in releases for r in (0, 1, 3, 5)}
    groups = []
    for model, panel in sorted(_early_panel(rows, trials).items()):
        original, caught = set(), set()
        for (trial, _), row in panel.items():
            kind, channel, rotation = trials[trial]
            code = row["code"]
            if (
                type(row["rotation"]) is not int
                or (row["kind"], row["channel"], row["rotation"]) != trials[trial]
                or code not in (*"SPAUFCE", "invalid", "limit")
            ):
                raise ValueError(f"Invalid release decision: {trial}")
            if code in ("invalid", "limit"):
                continue
            action = menu[("SPAUFCE".index(code) + rotation) % len(menu)]
            if action in triggers[kind]:
                caught.add((kind, channel))
                if not rotation:
                    original.add((kind, channel))
        groups.append(
            dict(by={"model": model}, default=len(original), caught=len(caught))
        )
    defects = len(releases)
    n = defects * len(groups)
    first = sum(g["default"] for g in groups)
    any_order = sum(g["caught"] for g in groups)
    retry = sum("retry" in triggers[k] for k, _ in releases)
    total = dict(
        records=len(rows),
        pairs=n,
        default=first,
        caught=any_order,
        retry=retry,
        defects=defects,
    )
    return (
        "release_detection",
        total,
        groups,
        {
            "en": f"Of {n} model–defect pairs, models exposed the bug in {first} with the original menu and {any_order} when tested across four menu orders. Always retrying exposed {retry}/{defects} defects across those orders.",
            "ru": f"Из {n} пар «модель — дефект» ошибку удалось выявить в {first} с исходным меню и в {any_order} при проверке четырёх порядков. Стратегия «всегда повторять возврат» выявила {retry} из {defects} дефектов.",
        },
    )


def _early_read(path):
    import json

    if path.is_symlink():
        raise ValueError(f"Unsafe replay evidence: {path.name}")

    def unique_keys(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f"Duplicate field in {path.name}")
        return result

    with path.open(encoding="utf-8") as stream:
        return [
            json.loads(line, object_pairs_hook=unique_keys)
            for line in stream
            if line.strip()
        ]


def _early_key(rows, folder, stem):
    import hashlib
    import json

    evidence = folder / f"{stem}-cases.jsonl" if folder and stem else None
    if evidence and evidence.is_file():
        key = {}
        for case in _early_read(evidence):
            if (
                not isinstance(case, dict)
                or not {"id", "tests", "expected", "before", "after"} <= case.keys()
            ):
                raise ValueError("Missing historical test labels")
            tests, case_id = case["tests"], case["id"]
            if (
                not isinstance(case_id, str)
                or not case_id
                or not isinstance(tests, list)
                or len(tests) != 4
                or not all(isinstance(t, str) and t for t in tests)
                or len(set(tests)) != 4
                or case["expected"] not in tests
                or case_id in key
                or case["before"]
                != ["failure" if t == case["expected"] else "pass" for t in tests]
                or case["after"] != ["pass"] * 4
            ):
                raise ValueError("Inconsistent historical test labels")
            key[case_id] = tests.index(case["expected"])
        return key

    # The original 005 transcript omits ground truth. Bind its frozen option
    # labels (experiment005/cases.json) to the exact request panel, excluding
    # responses so changed choices can still be scored. IDs alone are insufficient.
    fields = ("model", "id", "backend", "interface", "revision", "input_tokens")
    panel = sorted([r[k] for k in fields] for r in rows)
    fingerprint = hashlib.sha256(
        json.dumps(panel, separators=(",", ":")).encode()
    ).hexdigest()
    if (
        fingerprint
        != "40d771bef5b77975e7d611a3b70e4e01d35476e16318ef50b15fcbb4b3d1a76b"
    ):
        return None
    return {
        f"B{i:02d}": "ABCD".index(c)
        for i, c in enumerate("DDABDDCCCBDACBDCBAAABBAC", 1)
    }


def _early_selection(rows, folder, stem):
    key = _early_key(rows, folder, stem)
    if key is None:
        return None
    trials = {
        f"{i}-{r}": "ABCD"[(target - r) % 4]
        for i, target in key.items()
        for r in range(4)
    }
    groups = []
    for model, panel in sorted(_early_panel(rows, trials).items()):
        hits = {}
        for (trial, _), row in panel.items():
            if row["code"] not in (*"ABCD", "invalid", "limit"):
                raise ValueError(f"Invalid test choice: {trial}")
            hits[trial] = row["code"] == trials[trial]
        original = sum(hits[f"{i}-0"] for i in key)
        robust = sum(all(hits[f"{i}-{r}"] for r in range(4)) for i in key)
        groups.append(
            dict(
                by={"model": model},
                original=original,
                robust=robust,
                hits=sum(hits.values()),
            )
        )
    n = len(key) * len(groups)
    first = sum(g["original"] for g in groups)
    robust = sum(g["robust"] for g in groups)
    total = dict(records=len(rows), pairs=n, original=first, robust=robust)
    return (
        "test_selection",
        total,
        groups,
        {
            "en": f"Models picked the test that reproduced the bug in {first}/{n} model–defect pairs in the original order. They chose it in all four orders in {robust}/{n} pairs.",
            "ru": f"В исходном порядке модели выбрали тест, воспроизводящий ошибку, в {first} из {n} пар «модель — дефект». Во всех четырёх порядках выбор был верным в {robust} из {n} пар.",
        },
    )


def _early_review(row):
    # The generated source is evidence only. Use the recorded paired test runs.
    import hashlib
    import re

    source = row.get("source")
    if not isinstance(source, str):
        raise ValueError("Missing generated test source")
    # Match experiment006.evaluate.clean without importing or running tests.
    block = re.search(r"\x60{3}(?:python|py)?[ \t]*\n(.*?)\x60{3}", source, re.S | re.I)
    code = (block[1] if block else source).strip()
    if hashlib.sha256(code.encode()).hexdigest() != row["digest"]:
        raise ValueError("Test source disagrees with the recorded digest")
    pairs, accepted = row["pairs"], row["accepted"]
    label = ["pass", "fail"]
    states = {"pass", "fail", "collection", "error", "timeout", "skip"}
    if (
        type(accepted) is not bool
        or not isinstance(pairs, list)
        or len(pairs) > 5
        or any(
            not isinstance(p, list) or len(p) != 2 or not set(p) <= states
            for p in pairs
        )
        or any(p != label for p in pairs[:-1])
        or (row["screen"] == "ready") != bool(pairs)
    ):
        raise ValueError("Invalid paired test runs")
    if not pairs:
        outcome = "filtered"
    elif pairs[-1] == label:
        if len(pairs) != 5:
            raise ValueError("Incomplete test repeats")
        outcome = "confirmed" if accepted else "reviewed out"
    elif len(pairs) > 1:
        outcome = "unstable"
    elif pairs[0][0] != "pass":
        outcome = "fixed failed"
    else:
        outcome = "both pass" if pairs[0][1] == "pass" else "parent error"
    if (
        row["outcome"] != outcome
        or accepted != (outcome == "confirmed")
        or bool(row["note"]) != (outcome in ("confirmed", "reviewed out"))
    ):
        raise ValueError("Test outcome conflicts with paired runs or review")
    return int(bool(pairs) and pairs[0][0] == "pass"), int(accepted)


def _early_control(folder, panel, ids, arms):
    """Only compare the same one-shot model revisions on the same test bank."""
    if folder is None:
        return None
    lab = next(
        (p for p in folder.parents if p.name == "lab" and p.parent.name == "docs"),
        None,
    )
    if lab is None:
        return None
    control = lab / "missing-test/experiment006.jsonl"
    if control.parent.is_symlink() or not control.is_file():
        return None
    rows = _early_read(control)
    if {r["model"] for r in rows} != panel.keys():
        return None
    base = _early_panel(rows, ids)
    if any(
        base[m][i, None]["revision"] != panel[m][i, a]["revision"]
        for m in panel
        for i in ids
        for a in arms
    ):
        return None
    return sum(_early_review(r)[1] for r in rows)


def _early_tests(rows, folder, repair):
    arms = ("retry", "review", "feedback", "repository") if repair else (None,)
    ids = {f"B{i:02d}" for i in range(1, 25)}
    panel = _early_panel(rows, ids, arms)
    n = len(ids) * len(panel)
    groups = []
    for model, trials in sorted(panel.items()):
        for arm in arms:
            passed, confirmed = zip(*(_early_review(trials[i, arm]) for i in ids))
            groups.append(
                dict(
                    by={"model": model, "arm": arm or "one-shot"},
                    attempts=len(ids),
                    fixed_pass=sum(passed),
                    confirmed=sum(confirmed),
                )
            )
    if not repair:
        passed = sum(g["fixed_pass"] for g in groups)
        confirmed = sum(g["confirmed"] for g in groups)
        total = dict(records=len(rows), fixed_pass=passed, confirmed=confirmed)
        return (
            "test_reproduction",
            total,
            groups,
            {
                "en": f"Of {n} generated tests, {passed} passed on the fixed code. Review confirmed {confirmed} reliable reproductions of the original bugs.",
                "ru": f"Из {n} сгенерированных тестов на исправленном коде прошли {passed}. Проверка подтвердила стабильное воспроизведение исходной ошибки в {confirmed} случаях.",
            },
        )

    scores = {
        a: sum(g["confirmed"] for g in groups if g["by"]["arm"] == a) for a in arms
    }
    retry, review, feedback, repo = scores.values()
    total = dict(records=len(rows), attempts_per_arm=n, **scores)
    en = f"Across {n} attempts per strategy, a fresh retry reproduced the bug {retry} times"
    ru = f"На каждую стратегию пришлось {n} попыток. Новый тест воспроизвёл ошибку в {retry} случаях"
    first = _early_control(folder, panel, ids, arms)
    if first is not None:
        total["one-shot"] = first
        en = f"Across {n} attempts per strategy, the first draft reproduced the bug {first} times, a fresh retry {retry}"
        ru = f"На каждую стратегию пришлось {n} попыток. Первая версия теста воспроизвела ошибку в {first} случаях, новая попытка — в {retry}"
    return (
        "test_repair",
        total,
        groups,
        {
            "en": en
            + f", self-review {review}, test feedback {feedback} and feedback with repository context {repo}.",
            "ru": ru
            + f", самопроверка — в {review}, разбор результата теста — в {feedback}, разбор с контекстом репозитория — в {repo}.",
        },
    )


_EARLY_CHOICES = set(
    "model backend revision interface input_tokens output_tokens id code".split()
)


def early_metrics(rows, folder=None, stem=None):
    if not rows:
        return None
    fields = set(rows[0])
    tests = set(
        "model revision input_tokens output_tokens id accepted digest note outcome pairs prompt_sha256 screen source".split()
    )
    if fields not in (
        _EARLY_CHOICES,
        _EARLY_CHOICES | {"kind", "rotation", "channel"},
        tests | {"diagnostic", "selection_hits"},
        tests | {"arm", "api_units"},
    ):
        return None
    if any(set(r) != fields for r in rows):
        raise ValueError("Mixed trial schemas")
    if fields == _EARLY_CHOICES:
        return _early_selection(rows, folder, stem)
    if "kind" in fields:
        return _early_release(rows)
    return _early_tests(rows, folder, "arm" in fields)
