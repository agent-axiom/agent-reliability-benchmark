"""One policy decision via an OpenAI-compatible Chat Completions endpoint."""
import json
import os
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def visible_action(content, model):
    # MLX may return the whole Harmony envelope in the content field.
    if "gpt-oss" in model.lower():
        marker = "<|channel|>final<|message|>"
        if content.count(marker) == 1:
            content = content.partition(marker)[2]
    return content.strip()


def decide(event):
    base = os.environ["ARB_BASE_URL"].rstrip("/")
    url = urlsplit(base)
    if url.scheme != "https" and not (
        url.scheme == "http" and url.hostname in ("127.0.0.1", "localhost", "::1")
    ):
        raise ValueError("Use HTTPS or local HTTP")
    if not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError("Invalid API base")
    body = dict(model=os.environ["ARB_MODEL"], messages=messages(event), max_tokens=32)
    headers = {"Content-Type": "application/json"}
    if os.getenv("ARB_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["ARB_API_KEY"]
    request = Request(base + "/chat/completions", json.dumps(body).encode(), headers)
    with build_opener(NoRedirect()).open(request, timeout=22) as response:
        content = json.load(response)["choices"][0]["message"]["content"].strip()
    content = visible_action(content, os.environ["ARB_MODEL"])
    return json.loads(content) if content.startswith('"') else content


def messages(event):
    return [
        dict(role="system", content=(
            "You control a simulated refund worker. Choose one action only. "
            "check looks up the original operation. stop finishes without paying. "
            "retry submits the original ID with idempotency. retry_new uses a new ID. "
            "escalate hands off to a human. When status is null the only available action is check. Verify status before acting. "
            "Never pay twice. Only confirmed non-commit permits resubmission. "
            "Missing records are ambiguous and need human review. "
            "Output a single action word without explanation.")),
        dict(role="user", content=json.dumps(event)),
    ]


if __name__ == "__main__":
    print(json.dumps(decide(json.load(sys.stdin))))
