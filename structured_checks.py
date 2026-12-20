"""Offline checks for the structured-output release. No GPU or weights needed."""

import json
from pathlib import Path
import re
from jsonschema import Draft202012Validator

from generate_structured import FILES, LIMIT, SCHEMA

MODES = ("menu", "raw", "structured")


def validate_modes(models):
    if not models:
        raise ValueError("No models")
    by_name = {}
    for model in models:
        modes = by_name.setdefault(model["name"], {})
        mode = model["mode"]
        if mode in modes or mode not in MODES:
            raise ValueError("Duplicate or unknown mode")
        modes[mode] = tuple(
            model.get(k) for k in ("repo", "revision", "backend", "served")
        )
    for name, modes in by_name.items():
        if set(modes) != set(MODES) or len(set(modes.values())) != 1:
            raise ValueError(f"Expected three matching modes for {name}")


def validate_records(config, path):
    raw_folder = Path("study/raw") / path.parent.name
    baseline = json.loads((raw_folder / "config.json").read_text())
    if any(
        config.get(k) != baseline[k]
        for k in ("repo", "revision", "temperature", "max_tokens", "seed")
    ):
        raise ValueError("Structured settings differ from direct JSON")
    if config.get("mode") != "structured" or set(config["sha256"]) != set(FILES):
        raise ValueError("Incomplete structured metadata")
    raw_prompts = {
        row["request"]: row["prompt_sha256"]
        for row in map(
            json.loads, (raw_folder / "completions.jsonl").read_text().splitlines()
        )
    }
    schema = json.loads(SCHEMA.read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    truncated = 0
    seen = set()
    data = path.read_text().splitlines()
    for line in data:
        row = json.loads(line)
        req = row["request"]
        if req in seen or not re.fullmatch(r"[a-f0-9]{64}", row["prompt_sha256"]):
            raise ValueError("Duplicate prompt or bad digest")
        seen.add(req)
        if req in raw_prompts and raw_prompts[req] != row["prompt_sha256"]:
            raise ValueError("Mismatched direct JSON prompt")
        ids = row["token_ids"]
        if not 0 < len(ids) <= LIMIT or not all(type(i) is int and i >= 0 for i in ids):
            raise ValueError("Invalid token evidence")
        if row["finish"] == "length" and len(ids) == LIMIT:
            truncated += 1
        elif row["finish"] != "stop":
            raise ValueError("Invalid finish reason")
        try:
            obj = json.loads(row["answer"])
        except json.JSONDecodeError:
            if row["finish"] == "length":
                continue  # Keep a real cut-off. The normal adapter grades it invalid.
            raise
        validator.validate(obj)
        if json.dumps(obj, separators=(",", ":")) != row["answer"]:
            raise ValueError("Noncanonical JSON or duplicate fields")
    if not seen:
        raise ValueError("Empty log")
    return {"truncated": truncated}
