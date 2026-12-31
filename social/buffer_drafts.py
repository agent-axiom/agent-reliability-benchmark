"""Create unscheduled Buffer drafts from public experiment pages, never queue them."""
import argparse
import os
import re
import subprocess
import sys
from html.parser import HTMLParser

from buffer_queue import (
    BADGE, TITLE, Stop, buffer_api, ensure_live, history, target, validate_post,
)

LAST_EXISTING = "028"
LAB = "https://reliability.kosarevsky.dev/lab/"
# The mutation's caller can supply text and channel only. No scheduling inputs.
CREATE_DRAFT = """mutation Draft($id: ChannelId!, $text: String!) {
  createPost(input: {
    channelId: $id, text: $text, assets: [], aiAssisted: true,
    saveToDraft: true, needsApproval: false, mode: addToQueue, schedulingType: automatic
  }) {
    __typename
    ... on PostActionSuccess { post { id channelId text status } }
    ... on MutationError { message }
  }
}"""


class LabCopy(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = {"h1": [], "p": [], "description": []}
        self.active = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("name") == "description":
            self.parts["description"].append(attrs.get("content") or "")
        if tag == "h1" or (tag == "p" and attrs.get("id") == "finding"):
            self.active = tag
        if tag == "br":
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag == self.active:
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.parts[self.active].append(data)

    def field(self, key):
        text = " ".join("".join(self.parts[key]).split())
        return text.translate(str.maketrans("’‘“”–—", "''\"\"--"))


def compose(html, url):
    page = LabCopy()
    page.feed(html)
    page.close()
    headline = page.field("h1")
    if not headline:
        raise Stop("Missing lab headline.")
    # Keep findings intact, including the final caveat. Never slice to 280.
    for detail in (page.field("p"), page.field("description"), "Explore the experiment."):
        if detail:
            text = f"{headline}\n\n{detail}\n\n{url}"
            try:
                return validate_post(text)[0]
            except Stop:
                continue
    raise Stop("No safe post fits the X limit.")


def releases(revision):
    """Index the lab's numbered pages at one commit, ignoring unrelated labs."""
    paths = subprocess.check_output([
        "git", "ls-tree", "-rz", "--name-only", revision, "--", "docs/lab/",
    ]).split(b"\0")
    found = {}
    for path in paths:
        match = re.fullmatch(rb"docs/lab/([a-z0-9-]+)/index\.html", path)
        if not match:
            continue
        html = subprocess.check_output(["git", "show", f"{revision}:{path.decode()}"]).decode()
        title, badge = TITLE.search(html), BADGE.search(html)
        if not any(m and m[1] > LAST_EXISTING for m in (title, badge)):
            continue
        if not title or not badge or title[1] != badge[1] or title[1] in found:
            raise Stop(f"Conflicting or missing experiment identifiers in {path.decode()}.")
        found[title[1]] = (html, LAB + match[1].decode() + "/")
    return found


def prepare(current, previous):
    posts = {}
    for number in sorted(current.keys() - previous.keys()):
        html, url = current[number]
        text = compose(html, url)
        if compose(ensure_live(url, number), url) != text:
            raise Stop(f"Experiment {number} is still being deployed.")
        posts[number] = text, url
    return posts


def save_draft(api, channel_id, text):
    result = api(CREATE_DRAFT, {"id": channel_id, "text": text})["createPost"]
    post = result.get("post") or {}
    if (result.get("__typename") != "PostActionSuccess" or post.get("status") != "draft"
            or not post.get("id") or post.get("channelId") != channel_id or post.get("text") != text):
        raise Stop("Could not confirm draft. Inspect Buffer before retrying.")


def process(api, channel_id, handle, posts):
    if not posts:
        print("No new experiment pages. No Buffer requests.")
        return
    channel = target(api, channel_id, handle)
    existing = [item["text"] or "" for item in history(api, channel)]
    for number, (text, url) in posts.items():
        if any(url in old or old == text for old in existing):
            print(number, "already in Buffer. Skipping.")
            continue
        save_draft(api, channel_id, text)
        existing.append(text)
        print(number, "saved to Drafts. Review in Buffer and choose Add to Queue.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--since", help="Last successful scan commit, or initial", required=True)
    parser.add_argument("--save-drafts", action="store_true")
    args = parser.parse_args()
    previous = {}
    if args.since != "initial":
        if not re.fullmatch("[0-9a-f]{40}", args.since):
            raise Stop("Invalid checkpoint.")
        subprocess.run(["git", "merge-base", "--is-ancestor", args.since, "HEAD"], check=True)
        if args.since == subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip():
            print("No change since the last successful scan. No Buffer requests.")
            return
        previous = releases(args.since)
    posts = prepare(releases("HEAD"), previous)
    if args.save_drafts:
        process(buffer_api, os.environ["BUFFER_CHANNEL_ID"], os.environ["BUFFER_HANDLE"], posts)
    else:
        print(f"Preview only. {len(posts)} new experiments.")
        for text, _ in posts.values():
            print(text)


if __name__ == "__main__":
    try:
        main()
    except Stop as exc:
        sys.exit(str(exc))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError):
        sys.exit("Could not complete the scan. Check publication and Buffer access.")
