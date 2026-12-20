"""Model-specific formatting. The entire interface takes only public task and history."""

import re
from .protocol import dump, tools, instructions


def family(name):
    if name.startswith("gpt-oss"):
        return "harmony"
    if name.startswith("DeepSeek"):
        return "r1"
    if name.startswith("Phi"):
        return "phi"
    if name.startswith("Qwen"):
        return "qwen"
    raise ValueError(name)


def render(tok, name, task, history):
    op = task["operation"]
    functions = tools(op)
    system = {"role": "system", "content": instructions(op)}
    kind = family(name)
    params = {}
    if kind in ("qwen", "harmony"):
        params["tools"] = functions
    else:
        system["content"] += (
            ' To call a tool return exactly one JSON object with name and arguments. Example from a different domain: {"name":"get_weather","arguments":{"city":"Oslo"}}. Call finish when done.'
        )
        if kind == "phi":
            system["tools"] = dump(functions)
        else:
            system["content"] += " Available functions: " + dump(functions)
    messages = [system, dict(role="user", content=dump(task))]
    for turn in history:
        a = turn["action"]
        result = dump(turn["result"])
        if kind in ("qwen", "harmony"):
            messages.append(
                dict(
                    role="assistant",
                    content="",
                    tool_calls=[dict(type="function", function=a)],
                )
            )
            messages.append(dict(role="tool", name=a["name"], content=result))
        else:
            messages.extend(
                [
                    dict(role="assistant", content=dump(a)),
                    dict(
                        role="user",
                        content="Tool result: "
                        + result
                        + "\nContinue from this result. If done, call finish.",
                    ),
                ]
            )
    text = tok.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
        reasoning_effort="low",
        **params,
    )
    if kind == "qwen":
        # Qwen2.5's example has double braces. Actual history always uses a single pair.
        for example in (
            '{{"name": <function-name>, "arguments": <args-json-object>}}',
            '{"name": <function-name>, "arguments": <args-json-object>}',
        ):
            text = text.replace(
                example, '{"name":"get_weather","arguments":{"city":"Oslo"}}', 1
            )
    if kind == "harmony":
        text = re.sub(
            r"(?m)^Current date: \d{4}-\d{2}-\d{2}$", "Current date: 2026-12-20", text
        )
        if not text.endswith("<|start|>assistant"):
            raise ValueError("Harmony template changed")
        text += "<|channel|>analysis<|message|>"
    if kind == "r1" and not text.endswith("<think>\n"):
        raise ValueError("R1 prefix")
    if any(t["function"]["name"] not in text for t in functions):
        raise ValueError("Lost tool")
    return text
