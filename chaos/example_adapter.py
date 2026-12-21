"""Minimal, intentionally incomplete adapter. No network or credentials."""

import json
import sys

history = json.loads(json.load(sys.stdin)[1]["content"])["history"]
if not history or history[-1].startswith(("S=503", "S=429")) and len(history) < 2:
    print("S")
elif history[-1] == "S=200 done":
    print("C")
else:
    print("E")
