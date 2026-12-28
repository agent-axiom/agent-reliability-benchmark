"""Verify the pinned Git patches and new menus without executing upstream code."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiment022.sources import REPOS, ROOT, evidence, git  # noqa: E402

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for line in (
        (ROOT / "docs/lab/prior/experiment028-cases.jsonl").read_text().splitlines()
    ):
        c = json.loads(line)
        if c["repo"] not in REPOS or any(
            not re.fullmatch("[a-f0-9]{40}", c[key]) for key in ("parent", "fix")
        ):
            raise ValueError(c["id"])
        diff = git(
            folder / c["repo"].split("/")[1],
            "diff",
            "--no-renames",
            "-U0",
            c["parent"],
            c["fix"],
            "--",
            "*.py",
        )
        added = set(re.findall(r"^\+\s*(?:async )?def (test_\w+)\(", diff, re.M))
        removed = set(re.findall(r"^-\s*(?:async )?def (test_\w+)\(", diff, re.M))
        if added.intersection(c["choices"]) != {c["test"]} or c["test"] in removed:
            raise ValueError(f"Ambiguous menu on {c['id']}")
        # The subject can cite a closed issue before the actual pull request.
        title = git(
            folder / c["repo"].split("/")[1], "show", "-s", "--format=%s", c["fix"]
        )
        pr = re.search(r"\(#(\d+)\)\s*$", title)
        if not pr or pr[1] != c["pr"]:
            raise ValueError(c["id"])
        if not any(
            all(c[k] == v for k, v in row.items() if k != "pr")
            for row in evidence(folder, c["repo"], c["fix"])
        ):
            raise ValueError(c["id"])
    print("All sources matched")
