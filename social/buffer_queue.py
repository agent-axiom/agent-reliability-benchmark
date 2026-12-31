"""Queue a reviewed, public benchmark result. Standard library only."""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener


class Stop(Exception):
    """Fail closed without logging tokens, post histories or response bodies."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


CLIENT = "AgentReliabilityBenchmark/1.0 (+https://github.com/agent-axiom/agent-reliability-benchmark)"

TARGET = """query Target($id: ChannelId!) {
  channel(input:{id:$id}) {
    id name service organizationId isLocked isDisconnected isQueuePaused
    timezone postingSchedule { day paused times }
  }
}"""
HISTORY = """query History($org: OrganizationId!, $id: ChannelId!, $after: String) {
  posts(first:100, after:$after, input:{organizationId:$org, filter:{
    channelIds:[$id], status:[draft, needs_approval, scheduled, sending, sent, error]
  }}) {
    edges { node { id channelId text status } }
    pageInfo { hasNextPage endCursor }
  }
}"""
ADD = """mutation Add($input: CreatePostInput!) {
  createPost(input:$input) {
    __typename
    ... on PostActionSuccess { post { id channelId text status dueAt } }
    ... on MutationError { message }
  }
}"""


def read_post(path):
    if not re.fullmatch(r"[0-9]{3}\.txt", path.name) or path.is_symlink():
        raise Stop("Use a regular numbered post file.")
    return validate_post(path.read_text(encoding="utf-8").strip())


def validate_post(text):
    body, _, url = text.rpartition("\n")
    if (not re.fullmatch(r"[ -~\n]{1,280}", text) or not body.strip()
            or re.search(r"@|://|www\.|[a-z0-9-]+\.[a-z]{2,}\b", body, re.I)
            or not re.fullmatch(r"https://reliability\.kosarevsky\.dev/lab/[a-z0-9-]+/", url)):
        raise Stop("Check post length, plain English text, mentions and the single lab link.")
    return text, url


TITLE = re.compile(r"<title>[^<]*?\bAgent Anvil\s+([0-9]{3})\s*</title>", re.I)
BADGE = re.compile(r'>\s*Agent Anvil\s*/\s*Experiment\s+([0-9]{3})\s*<', re.I)


def ensure_live(url, number):
    req = Request(url, headers={"User-Agent": CLIENT, "Accept": "text/html"})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        page = response.read(512_000).decode("utf-8")
        # Lab pages discuss earlier experiments in the body. Only the page's own
        # title and experiment badge identify the result we intend to announce.
        title = TITLE.search(page)
        badge = BADGE.search(page)
        if (response.status != 200 or response.headers.get_content_type() != "text/html"
                or not title or not badge or title[1] != number or badge[1] != number):
            raise Stop("This experiment is not visible at its published lab URL.")
        return page


def buffer_api(query, variables):
    key = os.environ.get("BUFFER_API_KEY")
    if not key:
        raise Stop("Missing Buffer key.")
    req = Request("https://api.buffer.com", json.dumps(dict(query=query, variables=variables)).encode(),
                  {"User-Agent": CLIENT, "Content-Type": "application/json",
                   "Authorization": "Bearer " + key})
    with build_opener(NoRedirect()).open(req, timeout=20) as response:
        result = json.load(response)
        if query != ADD and any(re.search(r"\br=0\b", s) for s in response.headers.get_all("RateLimit", [])):
            raise Stop("Free request limit reached.")
    if result.get("errors") or not result.get("data"):
        raise Stop("Buffer rejected a query. Verify key permissions and check the queue.")
    return result["data"]


def history(api, channel):
    after, cursors = None, set()
    for _ in range(20):
        page = api(HISTORY, {"org": channel["organizationId"], "id": channel["id"],
                             "after": after})["posts"]
        for edge in page["edges"]:
            item = edge["node"]
            if item["channelId"] != channel["id"]:
                raise Stop("Unexpected channel in history.")
            yield item
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            return
        after = info["endCursor"]
        if not after or after in cursors:
            raise Stop("Invalid history cursor.")
        cursors.add(after)
    raise Stop("History exceeds the scan limit. No post added.")


def target(api, channel_id, handle):
    channel = api(TARGET, {"id": channel_id})["channel"]
    if (not channel_id or not re.fullmatch(r"@?[a-zA-Z0-9_]{1,15}", handle)
            or channel["id"] != channel_id or channel["service"] != "twitter"
            or channel["name"].lstrip("@").lower() != handle.lstrip("@").lower()
            or any(channel[k] is not False for k in ("isLocked", "isDisconnected", "isQueuePaused"))):
        raise Stop("Wrong or inactive X channel.")
    slots = sorted((d["day"], t) for d in channel["postingSchedule"]
                   if d["paused"] is False for t in d["times"])
    if channel["timezone"] != "Europe/Moscow" or slots != [("thu", "19:00"), ("tue", "19:00")]:
        raise Stop("Confirm the Tuesday and Thursday 19:00 Moscow schedule.")
    return channel


def enqueue(api, channel_id, handle, text, url, *, send=False):
    channel = target(api, channel_id, handle)
    queued = 0
    for item in history(api, channel):
        old = item["text"] or ""
        if url in old or " ".join(old.split()) == " ".join(text.split()):
            if item["status"] in ("error", "draft", "needs_approval"):
                raise Stop("Resolve an existing failed post or draft in Buffer first.")
            return "duplicate"
        queued += item["status"] in ("scheduled", "sending")
    if queued >= 10:
        raise Stop("Buffer Free queue full. Wait for an open slot.")
    if not send:
        return "ready"
    payload = dict(channelId=channel_id, text=text, schedulingType="automatic",
                   mode="addToQueue", assets=[], needsApproval=False, saveToDraft=False,
                   aiAssisted=True)
    # Never retry a write. A timeout can mean Buffer accepted it.
    result = api(ADD, {"input": payload})["createPost"]
    post = result.get("post") or {}
    if (result.get("__typename") != "PostActionSuccess" or post.get("status") != "scheduled"
            or not post.get("id") or post.get("channelId") != channel_id
            or not post.get("dueAt") or post.get("text") != text):
        raise Stop("Unconfirmed write. Inspect Buffer before any manual retry.")
    print("Scheduled for", post["dueAt"])
    return "scheduled"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("number", nargs="?", default="check")
    parser.add_argument("--send", action="store_true")
    args = parser.parse_args()
    channel_id = os.environ.get("BUFFER_CHANNEL_ID", "")
    handle = os.environ.get("BUFFER_HANDLE", "")
    if args.number == "check" and not args.send:
        channel = target(buffer_api, channel_id, handle)
        count = sum(item["status"] == "scheduled" for item in history(buffer_api, channel))
        print("Verified X channel and schedule. Scheduled posts:", count)
        return
    if not re.fullmatch("[0-9]{3}", args.number):
        raise Stop("Use the three-digit experiment number.")
    path = Path(__file__).parent / "approved" / (args.number + ".txt")
    if path.parent.is_symlink():
        raise Stop("Invalid approval directory.")
    text, url = read_post(path)
    ensure_live(url, args.number)
    print(args.number, enqueue(buffer_api, channel_id, handle, text, url, send=args.send))


if __name__ == "__main__":
    try:
        main()
    except Stop as exc:
        sys.exit(str(exc))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        sys.exit("Could not verify the result. Inspect Buffer before any manual retry.")
