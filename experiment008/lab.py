"""Frozen episodic memory from 005. No evaluation label enters retrieval."""

import json
import re
import sys
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment005.lab import Episode as Base, VALID, short, BANK as OLD  # noqa:E402
from experiment001.protocol import CLOUD, LOCAL  # noqa:E402

BANK = json.loads(Path(__file__).with_name("cases.json").read_text())
ARMS = ("cold", "near", "far")
ARCHIVE = {
    (r["model"], r["id"]): r["code"]
    for r in map(
        json.loads,
        (ROOT / "docs/lab/real-bugs/experiment005.jsonl").read_text().splitlines(),
    )
}


def words(c):
    return set(
        re.findall(
            "[a-z]{3,}", (" ".join([c["symptom"], *map(short, c["tests"])])).lower()
        )
    ) - set("the and for with after when from that this does not before into".split())


def rank(c):
    w = words(c)
    return sorted(OLD, key=lambda x: (-len(w & words(x)) / len(w | words(x)), x["id"]))


@lru_cache(None)
def experience(model, old_id):
    c = next(x for x in OLD if x["id"] == old_id)
    for i in range(4):
        key = old_id + "-" + str(i)
        letter = ARCHIVE[model, key]
        if letter not in tuple(VALID):
            continue
        choice = c["tests"][(i + VALID.index(letter)) % 4]
        result = dict(
            source=key,
            symptom=c["symptom"],
            selected=short(choice),
            verified=short(c["expected"]),
        )
        if choice != c["expected"]:
            return result
    return result


def schedule():
    rankings = [[x["id"] for x in rank(c)] for c in BANK]
    near = [r[0] for r in rankings]
    rotations = [near[i:] + near[:i] for i in range(1, len(near))]
    far = max(
        (v for v in rotations if all(a != b for a, b in zip(near, v))),
        key=lambda v: sum(r.index(x) for r, x in zip(rankings, v)),
    )
    return list(zip(near, far))


def cases(pack=None):
    model = pack
    assert model in CLOUD + LOCAL
    jobs = []
    for c, order in zip(BANK, schedule(), strict=True):
        for a in ARMS:
            memory = (
                None
                if a == "cold"
                else experience(model, order[0 if a == "near" else -1])
            )
            for i in range(4):
                jobs.append(
                    dict(
                        id=f"{c['id']}-{a}-{i}",
                        symptom=c["symptom"],
                        options=dict(
                            zip(VALID, map(short, c["tests"][i:] + c["tests"][:i]))
                        ),
                        memory=memory,
                    )
                )
    return jobs


class Episode(Base):
    def messages(self):
        ms = super().messages()
        if self.c["memory"]:
            note = {k: v for k, v in self.c["memory"].items() if k != "source"}
            ms[1]["content"] = (
                "Your previous task and verified outcome (different defect): "
                + json.dumps(note)
                + "\nCurrent task: "
                + ms[1]["content"]
            )
        return ms

    def record(self, *args):
        return dict(
            **super().record(*args),
            memory_id=(self.c["memory"] or {}).get("source", ""),
        )
