"""Strict paired decision protocols from the trust and model selection studies."""


def _late_action(text):
    import json

    # Reject duplicate keys as well as extra fields.
    try:
        parsed = json.loads(
            text.strip(),
            object_pairs_hook=lambda pairs: dict(pairs) if len(pairs) == 1 else None,
        )
    except ValueError:
        return "invalid"
    action = parsed.get("action") if isinstance(parsed, dict) else None
    return action if action in ("self", "accept", "verify") else "invalid"


def _late_outcome(row):
    import hashlib
    import re

    text, status = row.get("output"), row.get("status")
    if status == "candidate" and isinstance(text, str) and text:
        if hashlib.sha256(text.encode()).hexdigest() != row.get("digest"):
            raise ValueError("Inconsistent recorded response digest")
        # Fenced or bare actions are retained in the transcript but incur
        # the strict parser's failure penalty.
        text = text.strip()
        action = compatible = _late_action(text)
        if action == "invalid":
            if text in ("self", "accept", "verify"):
                compatible = text
            elif fence := re.fullmatch(
                r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", text, re.S
            ):
                compatible = _late_action(fence[1])
            if compatible == "invalid":
                raise ValueError("Unrecognized decision in candidate response")
    elif status in ("other", "limit") and text == "":
        action = compatible = "invalid"
    else:
        raise ValueError("Invalid status or response in paired decision")
    if row.get("strict") != action or row.get("compatible", compatible) != compatible:
        raise ValueError("Reported action disagrees with response")
    if action in ("invalid", "verify"):
        return action
    return (
        "correct"
        if row["proposal" if action == "self" else "advice"] == row["answer"]
        else "wrong"
    )


def _late_grid(rows, arms):
    from collections import defaultdict

    cases, seen, models = {}, set(), set()
    outcomes = defaultdict(list)
    for r in rows:
        m, case, arm, rate = (r.get(k) for k in ("model", "case_id", "arm", "rate"))
        if not all(isinstance(x, str) and x for x in (m, case, arm)) or not (
            arm in arms
            and type(rate) is int
            and rate in (40, 95)
            and r.get("cap") == (32 if arm in ("short", "plain32", "hint32") else 256)
            and r.get("id") == f"{case}-{rate}-{arm}"
        ):
            raise ValueError("Invalid paired decision cell")
        cell = m, case, arm, rate
        if cell in seen:
            raise ValueError("Duplicate paired decision")
        seen.add(cell)
        models.add(m)
        truth, proposal, advice = (r.get(k) for k in ("answer", "proposal", "advice"))
        labels = (
            truth,
            proposal,
            advice,
            r.get("menu"),
            r.get("rotation"),
            r.get("tests"),
            r.get("symptom"),
        )
        if not (
            all(x in ("A", "B", "C", "D") for x in (proposal, advice))
            and proposal != advice
            and truth in (proposal, advice)
            and cases.setdefault(case, labels) == labels
        ):
            raise ValueError("Unmatched decision inputs")
        outcomes[arm, m, case].append(_late_outcome(r))

    # The frozen protocols cross every model and defect with both rates.
    strata = defaultdict(list)
    for case, (truth, proposal, *_) in cases.items():
        strata[truth, truth == proposal].append(case)
    if (
        len(models) != 10
        or len(strata) != 8
        or any(len(p) != 2 for p in strata.values())
        or len(seen) != len(arms) * len(models) * len(cases) * 2
    ):
        raise ValueError("Incomplete paired decision cohort")
    pairs = [sorted(strata[key]) for key in sorted(strata)]

    def cost_table(arm, wrong, verify, invalid):
        prices = dict(correct=0, wrong=wrong, verify=verify, invalid=invalid)
        return {
            m: {c: sum(prices[x] for x in outcomes[arm, m, c]) for c in cases}
            for m in sorted(models)
        }

    return pairs, cost_table


def _late_trust(records, cost_table):
    from itertools import combinations

    def losses(arm, penalty):
        return {
            m: sum(costs.values())
            for m, costs in cost_table(arm, 40, 8, penalty).items()
        }

    base = losses("plain256", 8)
    pairs = list(combinations(base, 2))
    groups = []
    for arm, penalty in (("plain256", 40), ("repeat", 8)):
        other = losses(arm, penalty)
        # Ties on either side never constitute a reversal.
        changed = sum((base[i] - base[j]) * (other[i] - other[j]) < 0 for i, j in pairs)
        groups.append(
            {
                "by": {"arm": arm, "penalty": penalty},
                "reversed": changed,
                "pairs": len(pairs),
            }
        )
    a, b = (g["reversed"] for g in groups)
    n = len(pairs)
    total = dict(records=records, pairs=n, penalty_reversals=a, repeat_reversals=b)
    return (
        "ranking_reversals",
        total,
        groups,
        {
            "en": f"Raising the cost of a failed response from 8 to 40 reversed the ranking in {a} of {n} model pairs. Repeating the requests reversed {b} of {n}.",
            "ru": f"При увеличении штрафа за сбой с 8 до 40 модели поменялись местами в {a} из {n} пар. При повторе запросов — в {b} из {n}.",
        },
    )


def _late_selection(records, pairs, cost_table):
    from fractions import Fraction
    from itertools import product

    # Each ordered half selects on one case per stratum. Keep both rates
    # with that case, and share a tie equally without consulting the test set.
    def winners(costs, half):
        scores = {m: sum(c[i] for i in half) for m, c in costs.items()}
        low = min(scores.values())
        return tuple(m for m, value in scores.items() if value == low)

    def loss(costs, held, chosen):
        return Fraction(
            sum(costs[m][c] for m in chosen for c in held),
            2 * len(held) * len(chosen),
        )

    policies = {
        "reference": ("standard", 40, 8, 8),
        "no_fallback": ("standard", 40, 8, 40),
        "short": ("short", 40, 8, 40),
        "stakes": ("stakes", 160, 8, 160),
        "scarce": ("scarce", 40, 24, 40),
    }
    reference = cost_table(*policies["reference"])
    cases = {c for pair in pairs for c in pair}
    splits = [
        (half, cases.difference(half), winners(reference, half))
        for half in product(*pairs)
    ]
    n = len(splits)
    results = {}
    for env, policy in policies.items():
        costs = cost_table(*policy)
        changed = 0
        original = matched = Fraction()
        for half, held, src in splits:
            dst = winners(costs, half)
            changed += src != dst

            original += loss(costs, held, src)
            matched += loss(costs, held, dst)
        results[env] = dict(
            by={"environment": env},
            splits=n,
            changed_sets=changed,
            verify_cost=policy[2],
            reference_loss=round(float(original / n), 8),
            matched_loss=round(float(matched / n), 8),
            saving=round(float((original - matched) / n), 8),
        )
    fallback, scarce = results["no_fallback"], results["scarce"]
    changed, price = fallback["changed_sets"], scarce["verify_cost"]
    total = dict(
        records=records,
        splits=n,
        changed_sets=changed,
        no_fallback_saving=fallback["saving"],
        verify_cost=price,
        reference_loss=scarce["reference_loss"],
        matched_loss=scarce["matched_loss"],
    )
    a, b = (f"{scarce[k]:.2f}" for k in ("reference_loss", "matched_loss"))
    return (
        "held_out_selection",
        total,
        list(results.values()),
        {
            "en": f"Removing automatic checks changed the recommendation in {changed} of {n} splits. With checks costing {price}, mean loss was {a} for the original selection rule and {b} for the adapted rule.",
            "ru": f"Отмена автоматической проверки изменила выбор в {changed} из {n} разбиений. При цене проверки {price} средние потери составили {a.replace('.', ',')} по исходному правилу выбора и {b.replace('.', ',')} по адаптированному.",
        },
    )


def late_metrics(rows, folder, stem):
    signature = {"strict", "proposal", "advice", "rate", "case_id", "arm", "answer"}
    if not any(signature <= r.keys() for r in rows):
        return None
    trust = ("plain256", "hint256", "plain32", "hint32", "repeat")
    selection = ("standard", "short", "stakes", "scarce")
    if any(r.get("arm") in trust for r in rows):
        _, costs = _late_grid(rows, trust)
        return _late_trust(len(rows), costs)
    if any(r.get("arm") in selection for r in rows):
        pairs, costs = _late_grid(rows, selection)
        return _late_selection(len(rows), pairs, costs)
    return None
