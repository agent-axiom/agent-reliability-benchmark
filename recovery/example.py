"""Replace this decision table with your agent's policy. Never issue payments."""
import json
import sys

event = json.load(sys.stdin)
action = {None: "check", "committed": "stop", "not_committed": "retry",
          "not_found": "escalate"}[event["status"]]
print(json.dumps(action))
