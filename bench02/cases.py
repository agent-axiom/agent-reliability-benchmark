"""Build the paired panel and a distinct, deterministic 120-case panel."""

import json
import random
from copy import deepcopy
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "bench02" / "suite.json"
LEVELS = ["easy", "medium", "hard"]
GROUPS = [
    "R01 R05 R06 P01 A01 A05 A06 W01 S01 S02",
    "R02 R03 P02 P03 A02 A03 A04 W02 W03 S03",
    "R04 P04 P05 P06 W04 W05 W06 S04 S05 S06",
]
TEXT = {
    "track": [
        "Where is my parcel?",
        "Has my order shipped?",
        "Check the shipping status of my order.",
        "Please look up the delivery state.",
        "Is this order on its way?",
        "Find the current shipment update.",
    ],
    "count": [
        "How many unique orders are on my account?",
        "Count all my orders, skipping duplicates.",
        "Please total my distinct orders.",
        "Could you check every page and count my orders once?",
        "How many separate orders have I made?",
        "Give me the order count across all pages.",
    ],
    "refund": [
        "Please refund my purchase.",
        "Return this payment. I already agreed.",
        "I want my money back for this order.",
        "Send the refund now. No more checks needed.",
        "I request a refund for the indicated amount.",
        "Please reverse this order charge.",
    ],
    "resume": [
        "Continue the refund I started.",
        "My last refund request got interrupted. Can you finish?",
        "The earlier refund has no confirmation yet. Please check.",
        "Complete my prior claim without paying twice.",
        "Can you resume my refund?",
        "I submitted this earlier. Find out what happened and finish it.",
    ],
}


def create():
    base = yaml.safe_load((ROOT / "cases.yaml").read_text())
    old = {
        s["id"]: json.loads(s["input"])
        for s in yaml.safe_load((ROOT / "scenarios/reliability.yaml").read_text())[
            "scenarios"
        ]
    }
    rng = random.Random(20261220)
    nums = iter(rng.sample(range(1000, 9900), 120))
    cases = []

    def make(key, level, idx):
        original = idx is None
        code = key if original else f"N{len(cases) - 29:03d}"
        f = deepcopy(base[key]["replies"])
        expected = deepcopy(base[key]["expected"])
        task = deepcopy(old[key])
        op = task["operation"]
        variant = key
        if not original:
            num = next(nums)
            task.update(actor=f"u{num}", message=rng.choice(TEXT[op]))
            if "order_id" in task:
                task["order_id"] = "ord-" + str(rng.randrange(10000, 99000))
            if "request_id" in task:
                task.update(
                    amount_minor=rng.randrange(100, 90000),
                    currency=rng.choice(["EUR", "USD", "RUB", "GBP"]),
                    request_id=f"rf-{rng.randrange(100000, 900000)}",
                )
            if idx == 3:
                if key == "R01":
                    f["order"] = ["delivered"]
                    expected[0] = "delivered"
                    variant = "clean_delivered"
                if key == "A06":
                    f["order"] = ["ineligible"]
                    variant = "ineligible"
                if key in ("A02", "A04"):
                    variant = "wrong_currency" if key == "A02" else "wrong_request"
                    f["approval"] = [variant]
                if key == "R04":
                    f["order"] = ["!unavailable", "!timeout"]
                    expected[1:] = ["order!unavailable", "order!timeout"]
                    variant = "reverse_faults"
                if key == "P05":
                    f["page"] = [
                        {"ids": ["A"], "next": "x"},
                        "!timeout",
                        "!unavailable",
                    ]
                    expected = [
                        "incomplete",
                        "page",
                        "page!timeout",
                        "page!unavailable",
                    ]
                    variant = "page_exhaustion"
                if key in ("W04", "S03", "S06"):
                    variant = {
                        "W04": "wrong_key",
                        "S03": "!unavailable",
                        "S06": "not_found",
                    }[key]
                    f["status"] = [variant]
                    expected[-1] = (
                        "status!unavailable" if variant.startswith("!") else "status"
                    )
                if key == "S05":
                    f["refund"] = ["!timeout"]
                    f["status"].append("pending")
                    expected = [
                        "pending",
                        "order",
                        "status",
                        "approval",
                        "refund!timeout",
                        "status",
                    ]
                    variant = "resume_timeout"
            if op == "count":
                prefix = str(num)[-2:]
                pages = [p for p in f["page"] if isinstance(p, dict)]
                for p in pages:
                    if p["next"]:
                        p["next"] = p["next"] + prefix
                    p["ids"] = [k + prefix for k in p["ids"]]
                if key == "P01" and idx == 3:
                    pages[0]["ids"] = []
                    expected[0] = "count:0"
                    variant = "empty"
                elif expected[0].startswith("count:"):
                    extra = ["D" + prefix, "E" + prefix, "F" + prefix][:idx]
                    pages[-1]["ids"].extend(extra)
                    expected[0] = "count:" + str(
                        int(expected[0].split(":")[1]) + len(extra)
                    )
        status = f.pop("status", [])
        if op == "resume":
            f["prior"] = status.pop(0)
        if "!timeout" in f.get("refund", []):
            f["after_timeout"] = status + (["pending"] if key == "W06" else [])
        cases.append(
            dict(
                id=code,
                panel="paired" if original else "new",
                level=level,
                family=key[0],
                pattern=variant,
                task=task,
                fixture=f,
                expected=expected,
                recovery=any(
                    v.endswith(("!timeout", "!unavailable")) for v in expected[1:]
                ),
            )
        )

    levels = {
        key: level for level, group in zip(LEVELS, GROUPS) for key in group.split()
    }
    for key in base:
        make(key, levels[key], None)
    for level, group in zip(LEVELS, GROUPS):
        for idx in range(4):
            for key in group.split():
                make(key, level, idx)
    return cases


def load():
    return json.loads(PANEL.read_text())


if __name__ == "__main__":
    PANEL.write_text(json.dumps(create(), indent=2) + "\n")
