"""Offline data reconciliation for the numbered labs. Never collect new responses."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

from lab_pages import lab_pages
from replay_finding import finding as replay_finding
from replay_inference import prepare_plan
from replay_registry import digest, discover, generate, validate_method, verify
from replay_sources import description_snapshot, inference_context
from translate_ru import validate


DATA = Path("site/experiment_data.json")
CHOICES = "docs/lab/real-bugs/experiment005.jsonl"
TESTS = "docs/lab/missing-test/experiment006.jsonl"
BUILTINS = tuple(f"{n:03d}" for n in range(1, 29))
# Same no-argument replay commands as the individual experiment workflows.
# Do not derive executable names or arguments from a data file.
SPECIAL = {
    "001": "build",
    "002": "build diagnose",
    "003": "build_panel",
    "004": "report",
    "005": "report",
    "006": "report sensitivity",
    "007": "paired_report",
    "015": "replay report",
    "016": "replay report",
    "017": "replay report",
    "018": "replay report stability",
    "019": "replay braces report",
    "021": "replay sensitivity",
}
FINDING = re.compile(r'<p\b(?=[^>]*\bid=["\x27]finding["\x27])[^>]*>.*?</p>', re.S)
LEAD = re.compile(r"</h1>(?P<indent>\s*)(?P<intro><p\b[^>]*>.*?</p>)?", re.S)


def inventory(root, methods=None):
    """Treat the snapshot as data, never as an arbitrary path or command list."""
    saved = json.loads((root / DATA).read_text(encoding="utf-8"))
    if methods is None:
        methods, _ = discover(root, BUILTINS)
    missing = set(BUILTINS) - saved.keys()
    orphaned = saved.keys() - set(BUILTINS) - methods.keys()
    if missing or orphaned:
        raise ValueError(
            f"Missing page, method or inventory for {sorted(missing | orphaned)} in {DATA}"
        )
    seen = set()
    for n, group in saved.items():
        if (
            set(group) != {"inputs", "outputs"}
            or not group["inputs"]
            or not group["outputs"]
        ):
            raise ValueError(f"Missing input or output inventory for {n}")
        if n in methods:
            validate_method(n, methods[n], group)
        for kind, entries in group.items():
            for name, version in entries.items():
                path = root / name
                dependency = n in methods and kind == "inputs"
                if (
                    (name in seen and not dependency)
                    or (
                        n not in methods
                        and not re.fullmatch(
                            rf"(?:docs/lab/(?:[a-z0-9-]+/)*[\w.-]+\.(?:csv|jsonl?|js)|experiment{n}/(?:[\w-]+\.json|RESULTS\.md|SENSITIVITY\.md|STABILITY\.md))",
                            name,
                        )
                    )
                    or not re.fullmatch("[0-9a-f]{64}", version)
                    or not path.is_file()
                    or path.resolve() != path.absolute()
                ):
                    raise ValueError(f"Missing or unsafe data file for {n}: {name}")
                if not dependency:
                    seen.add(name)
    return saved


def changed(root, saved, *, infer_missing=False):
    pending = {
        n: [
            name
            for paths in group.values()
            for name, old in paths.items()
            if digest(root / name) != old
        ]
        for n, group in saved.items()
    }
    # Optional declarations and answer keys can arrive after registration.
    for n, group in saved.items():
        if n in BUILTINS or pending[n]:
            continue
        for name in group["outputs"]:
            if not name.endswith(f"/experiment{n}-counts.json"):
                continue
            summary = json.loads((root / name).read_text(encoding="utf-8"))
            if not isinstance(summary, dict):
                continue
            if "description_sha256" in summary:
                folder = (root / name).parent
                experiment = root / f"experiment{n}"
                statements, current = description_snapshot(folder, experiment)
                if current != summary["description_sha256"]:
                    pending[n].append(f"experiment{n} metric description")
                elif "inference_context_sha256" in summary:
                    _, context = inference_context(folder, experiment, statements)
                    plan = experiment / "replay-plan.json"
                    if context != summary["inference_context_sha256"] or (
                        "inference" not in summary and (infer_missing or plan.exists())
                    ):
                        pending[n].append(f"experiment{n} inference context")
            cases = Path(name).with_name(f"experiment{n}-cases.jsonl")
            if (
                summary.get("case_file") is False
                and str(cases) not in group["inputs"]
                and (root / cases).is_file()
            ):
                pending[n].append(str(cases))
    return pending


def copy_inputs(root, stage, methods=None):
    # Run the official scripts in a disposable tree. A failing late replay must
    # not leave half a batch of changed tables or findings in the checkout.
    if methods is None:
        methods, missing = discover(root, BUILTINS)
        methods = methods | missing
    for name in (
        "bench02",
        "cloud",
        "docs/lab",
        *("experiment" + n for n in BUILTINS),
        *(f"experiment{n}" for n in methods if (root / f"experiment{n}").is_dir()),
    ):
        base = root / name
        if base.is_symlink() or any(p.is_symlink() for p in base.rglob("*")):
            raise ValueError(f"Unsafe symlink under {base}")
        shutil.copytree(
            base, stage / name, ignore=shutil.ignore_patterns("__pycache__", ".venv")
        )
    for name in (
        Path("README.md"),
        Path("README.ru.md"),
        Path("docs/index.html"),
        Path("site/experiment_sources.json"),
        DATA,
    ):
        if (root / name).resolve() != (root / name).absolute():
            raise ValueError(f"Unsafe path: {name}")
        (stage / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, stage / name)


def replay(stage, numbers=BUILTINS):
    # Several studies use earlier studies as frozen controls. Replaying in
    # order checks those pins against the newly produced tables as well.
    for n in numbers:
        for step in SPECIAL.get(n, "replay").split():
            script = f"experiment{n}/{step}.py"
            print("Replaying", script, flush=True)
            try:
                subprocess.run(
                    [sys.executable, "-BES", script],
                    cwd=stage,
                    env={"PATH": os.defpath, "HOME": str(stage.parent)},
                    check=True,
                    stdout=subprocess.DEVNULL,
                    timeout=240,
                )
            except subprocess.SubprocessError as exc:
                raise RuntimeError(
                    f"Replay failed in {script}. Check the recorded responses "
                    "and any frozen inputs from earlier experiments."
                ) from exc


def render_finding(page, text):
    """Keep the interactive status elements separate from the stable finding."""
    en, ru = text
    validate([en], [ru])
    tag = f'<p id="finding" data-ru="{escape(ru)}">{escape(en, quote=False)}</p>'
    html = page.source
    if FINDING.search(html):
        if len(FINDING.findall(html)) != 1:
            raise ValueError(f"Duplicate findings on {page.url}")
        return FINDING.sub(lambda _: tag, html)
    lead = LEAD.search(html)
    if not lead:
        raise ValueError(f"No place for the finding on {page.url}")
    # The original ledes of 004 and 017 are themselves numerical conclusions.
    original = {
        "004": "Ten model setups exposed every injected bug.",
        "017": "With or without a warning, agents got 54 of 160 critical tasks wrong.",
    }
    if not lead["intro"]:
        return html[: lead.end()] + tag + lead["indent"] + html[lead.end() :]
    replace = page.number in original and original[page.number] in " ".join(
        lead["intro"].split()
    )
    prefix = "" if replace else lead["intro"] + lead["indent"]
    return html[: lead.start("intro")] + prefix + tag + html[lead.end() :]


def update_page(page):
    if page.number not in BUILTINS:
        raise ValueError(f"No built-in finding for {page.number}")
    if page.number <= "010":
        from findings_early import finding
        from findings_early_notes import notes
    elif page.number <= "019":
        from findings_mid import finding
        from findings_mid_notes import notes
    else:
        from findings_late import finding
        from findings_late_notes import notes
    result = finding(page.number, page.folder)
    html = render_finding(page, result)
    html = notes(page.number, page.folder, html)
    (page.folder / "index.html").write_text(html, encoding="utf-8")
    return result


def only_selection_hits(before, after):
    """006 embeds the count of correct selections from 005 in its transcript."""
    field = rb'"selection_hits": [0-4](?=[,}])'
    return re.sub(field, b"", before) == re.sub(field, b"", after)


def reconcile(root, stage, saved, pending):
    """Only overwrite stale outputs. Reject edited evidence that fails replay."""
    pages = {
        page.number: page for page in lab_pages(stage / "docs").values() if page.number
    }
    files = set()
    results = {}
    for n, group in saved.items():
        if (
            n not in pages
            or str(pages[n].folder.relative_to(stage) / f"experiment{n}.jsonl")
            not in group["inputs"]
        ):
            raise ValueError(f"Unexpected experiment location for {n}")
        regenerate = bool(pending[n])
        for kind, paths in group.items():
            for name in paths:
                fresh = digest(stage / name)
                if digest(root / name) != fresh:
                    cross_check = (
                        name == TESTS
                        and CHOICES in pending["005"]
                        and only_selection_hits(
                            (root / name).read_bytes(), (stage / name).read_bytes()
                        )
                    )
                    if name in pending[n] or (kind == "inputs" and not cross_check):
                        raise ValueError(
                            f"Edited file disagrees with protocol replay: {name}"
                        )
                    files.add(Path(name))
                    regenerate = True
                paths[name] = fresh
        if regenerate:
            page = pages[n]
            results[n] = update_page(page)
            files.add(page.folder.relative_to(stage) / "index.html")
    refreshed = {p.number: p for p in lab_pages(stage / "docs").values()}
    for n, expected in results.items():
        page = refreshed[n]
        if (page.field("finding"), page.field("finding-ru")) != expected:
            raise ValueError(f"Finding was not preserved for {n}")
    return files


def register(root, stage, methods, saved, files, translator, proposer, plans):
    pages = {p.number: p for p in lab_pages(stage / "docs").values()}
    results = {}
    for n in sorted(methods, key=int):
        previous = saved.get(n)
        # Compare against the staged tree so updated controls also trigger replay.
        if (
            previous
            and not changed(stage, {n: previous}, infer_missing=proposer is not None)[n]
        ):
            continue
        plan = prepare_plan(stage, n, methods[n], previous, proposer)
        if plan:
            plans[plan] = previous["inputs"].get(str(plan)) if previous else None
        group, generated = verify(root, stage, n, methods[n], previous)
        saved[n] = group
        files.update(generated)
        page = pages[n]
        outputs = {Path(path).name for path in group["outputs"]}
        result = replay_finding(n, page.folder, outputs, translator)
        if result is None:
            message = f"Generate experiment{n}-finding.json for this custom metric."
            if previous and not (
                plan
                and all(
                    digest(stage / path) == old
                    for path, old in previous["inputs"].items()
                    if path != str(plan)
                )
            ):
                raise ValueError(message)
            print(
                f"Experiment {n} registered with authored copy. {message}",
                file=sys.stderr,
            )
            continue
        results[n] = result
        path = methods[n] / "index.html"
        (stage / path).write_text(render_finding(page, result), encoding="utf-8")
        files.add(path)
    return results


def sync_data(root, translator, plan_changes, proposer=None):
    """Sync data, page copy and indexes as a unit. Return False for a text-only edit."""
    existing, missing = discover(root, BUILTINS)
    methods = {
        n: folder
        for n, folder in existing.items()
        if (root / folder / f"experiment{n}.jsonl").is_file()
    }
    saved = inventory(root, methods)
    pending = changed(root, saved, infer_missing=proposer is not None)
    if not missing and not any(pending.values()) and methods.keys() <= saved.keys():
        return False
    if any(pending.values()):
        print("Data changes:", {n: names for n, names in pending.items() if names})
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp).resolve() / "replay"
        copy_inputs(root, stage, existing | missing)
        scripts = generate(stage, methods, missing)
        if new := methods.keys() - saved.keys():
            print("Registering experiments:", sorted(new, key=int), flush=True)
        files = set()
        if any(pending[n] for n in BUILTINS):
            replay(stage)
            files = reconcile(root, stage, {n: saved[n] for n in BUILTINS}, pending)
        plans = {}
        results = register(
            root, stage, methods, saved, files, translator, proposer, plans
        )
        (stage / DATA).write_text(
            json.dumps(saved, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        if any(changed(stage, inventory(stage, methods)).values()):
            raise ValueError("Replay changed another experiment's inputs")
        pages = lab_pages(stage / "docs")
        updates = plan_changes(stage, pages, translator, results)
        for path, text in updates.items():
            path.write_text(text, encoding="utf-8")
            files.add(path.relative_to(stage))
        # A downloaded model may take minutes to run. Recheck plan ownership
        # before copying any of the validated changes out of the disposable tree.
        for name, prior in plans.items():
            target = root / name
            if target.resolve() != target.absolute() or (
                (digest(target) if target.exists() else None) != prior
            ):
                raise ValueError(f"Replay plan changed during sync: {name}")
            if prior is None:
                scripts.append(name)
            else:
                files.add(name)
        # Never replace a file supplied by the author, even if it appeared during sync.
        for name in scripts:
            target = root / name
            target.parent.mkdir(exist_ok=True)
            if target.parent.is_symlink():
                raise ValueError(f"Unsafe replay path: {target}")
            with target.open("xb") as output:
                output.write((stage / name).read_bytes())
        for name in [*sorted(files), DATA]:
            if (
                not (root / name).exists()
                or (root / name).read_bytes() != (stage / name).read_bytes()
            ):
                shutil.copyfile(stage / name, root / name)
    return True
