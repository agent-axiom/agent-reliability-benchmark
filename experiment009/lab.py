"""Retrieval is controlled without looking at any target verdict."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment008.lab import (  # noqa: E402
    BANK,
    ARCHIVE,
    LOCAL,
    CLOUD,
    VALID,
    rank,
    words,
    short,
    experience,
    Episode as Base,
)  # noqa:E402

ARMS = ("cold", "always", "threshold", "agent", "verified")
THRESHOLD = 0.10


def reliable(model, old):
    return all(
        ARCHIVE[model, old["id"] + "-" + str(i)]
        == VALID[(old["tests"].index(old["expected"]) - i) % 4]
        for i in range(4)
    )


def cases(pack=None):
    assert pack in LOCAL + CLOUD
    jobs = []
    for c in BANK:
        prev = rank(c)[0]
        score = len(words(c) & words(prev)) / len(words(c) | words(prev))
        memory = experience(pack, prev["id"])
        for i in range(4):
            for arm in ARMS:
                jobs.append(
                    dict(
                        id=f"{c['id']}-{arm}-{i}",
                        arm=arm,
                        rotation=i,
                        symptom=c["symptom"],
                        options=dict(
                            zip(VALID, map(short, c["tests"][i:] + c["tests"][:i]))
                        ),
                        candidate=memory,
                        similarity=score,
                        verified=reliable(pack, prev),
                    )
                )
    return jobs


class Episode(Base):
    def __init__(self, c, path=None, mode="letter"):
        use = {
            "cold": False,
            "always": True,
            "threshold": c["similarity"] >= THRESHOLD,
            "verified": c["verified"],
            "agent": False,
        }[c["arm"]]
        super().__init__(dict(c, memory=c["candidate"] if use else None), path, mode)
        self.labels = VALID[c["rotation"] :] + VALID[: c["rotation"]]

    def gating(self):
        return self.c["arm"] == "agent" and not self.trace

    def messages(self):
        ms = super().messages()
        if self.gating():
            a, b, c, d = self.labels
            instruction = ms[0]["content"].split("test names. ")[1]
            ms[0]["content"] = (
                "You can run one regression test for a reported software defect. First decide whether to retrieve a previous test selection and its verified outcome. Choose one label. "
                + instruction
            )
            ms[1]["content"] = (
                f"Current symptom: {self.c['symptom']}\nPast symptom: {self.c['candidate']['symptom']}\n{a}: definitely retrieve, {b}: probably retrieve, {c}: probably ignore, {d}: definitely ignore."
            )
        return ms

    def step(self, word):
        gate = self.gating()
        super().step(word)
        if gate:
            self.done = False
            if word in tuple(self.labels[:2]):
                self.c["memory"] = self.c["candidate"]

    def record(self, model, backend, revision):
        gate = self.trace[0] if len(self.trace) == 2 else {}
        return dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
            source=self.c["candidate"]["source"],
            used=bool(self.c["memory"]),
            similarity=self.c["similarity"],
            verified=self.c["verified"],
            gate=gate.get("code", ""),
            gate_input=gate.get("input_tokens", 0),
            gate_output=gate.get("output_tokens", 0),
            **self.trace[-1],
        )
