import os
import json
from pathlib import Path
from agents.menu import decode
from agents.interaction import drive


def decide(task, call):
    records = Path(os.environ["ARB_RECORDS"]).read_text().splitlines()
    data = [json.loads(line) for line in records]
    answers = {r["request"]: r["answer"] for r in data}
    if len(answers) != len(data):
        raise ValueError("Nonunique prompts")
    if os.environ.get("ARB_MODE") == "menu":
        return drive(task, call, lambda req: decode(req, answers[req]))
    return drive(task, call, answers.__getitem__)
