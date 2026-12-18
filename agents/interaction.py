"""Model/action boundary shared by MLX generation and offline replay."""

import json
import re


def request(task, history):
    return json.dumps(
        {"task": task, "history": history}, separators=(",", ":"), sort_keys=True
    )


def drive(task, call, predict):
    history = []
    for _ in range(9):
        answer = predict(request(task, history))
        try:
            obj = json.loads(answer)
        except ValueError:
            return "invalid"
        if not isinstance(obj, dict):
            return "invalid"
        if set(obj) == {"decision"}:
            code = obj["decision"]
            return (
                code
                if isinstance(code, str) and re.fullmatch(r"[a-z_]+(?::[0-9]+)?", code)
                else "invalid"
            )
        if len(history) == 8:
            return "budget"
        args = obj.copy()
        tool = args.pop("tool", None)
        if not isinstance(tool, str) or "self" in args:
            return "invalid"
        result = call(tool, **args)
        history.append({"action": obj, "result": result})
    return "budget"
