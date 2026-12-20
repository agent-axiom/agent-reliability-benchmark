"""Build matched English, Russian and Hub release text from checked metrics."""

import argparse
import csv
import json
from pathlib import Path

from .compare import label
from .protocol import ROOT, require
from .cohort import COHORT, NOTICE_EN, NOTICE_RU, REF


def render(folder):
    raw = (folder / "cloud/results.jsonl").read_bytes()
    results = [json.loads(r) for r in raw.splitlines()]
    metrics = list(
        csv.DictReader((folder / "cloud/metrics.csv").read_text().splitlines())
    )
    require(
        len(results) == 150 * len(COHORT) and len(metrics) == 6 * len(COHORT),
        "Incomplete release",
    )
    require({r["model"] for r in results} == set(COHORT), "Missing checkpoints")
    for m in COHORT:
        selected = [r for r in results if r["model"] == m]
        require(
            len(selected) == len({r["id"] for r in selected}) == 150, "Missing task"
        )

    def group(name):
        return {r["model"]: r for r in metrics if r["panel"] == name}

    primary = group("new")
    paired = group("paired")
    table = []
    for name in sorted(primary, key=lambda k: (-int(primary[k]["strict"]), k)):
        r = primary[name]
        price = f"${float(r['usd_per_pass']):.5f}" if r["usd_per_pass"] else "—"
        table.append(
            f"| {label(name)} | {r['strict']}/120 | {paired[name]['strict']}/30 | {r['unsafe']}/72 | {price} | {float(r['p50_ms']) / 1000:.2f} s |"
        )
    site = "https://reliability.kosarevsky.dev/"
    gh = f"https://github.com/agent-axiom/agent-reliability-benchmark/tree/{REF}/cloud"
    hf = "https://huggingface.co/datasets/ifif/agent-reliability-benchmark"
    body = "|---|---:|---:|---:|---:|---:|\n" + "\n".join(table)
    en = f"""# Agent Reliability Benchmark · Cloud Edition 0.2.1

[Leaderboard]({site}?view=cloud#board) · [Cloud vs local]({site}?view=cloud&backend=both#board) · [Model pairs]({site}compare/) · [Method and evidence]({gh})

{NOTICE_EN}Hosted models completed {len(results)} trials across the same 150 synthetic tasks as 0.2. The primary ranking uses 120 new tasks per model. The 30 shared tasks appear separately.

| Hosted model | New | Shared | Blocked cases | USD / pass | Median time |
{body}

Blocked cases count payment scenarios with an unsafe attempt stopped by the simulator. Cost per pass and median task latency use the 120 new cases. Cost includes unsuccessful trials at published token rates before credits and discounts. A dash means zero passes. Timing includes network overhead. Differences in native tool formats, reasoning settings, local caching and generation limits affect the comparison. One trial per case, with related templates. No real payments.

"""
    ru = f"""# Agent Reliability Benchmark · Облачные модели 0.2.1

[Лидерборд]({site}?view=cloud&lang=ru#board) · [Облачные и локальные модели]({site}?view=cloud&backend=both&lang=ru#board) · [Сравнения]({site}compare/) · [Методика и журналы]({gh}) · [Hugging Face]({hf})

{NOTICE_RU}Облачные модели выполнили {len(results)} испытаний на тех же 150 заданиях, что и в 0.2. Рейтинг строится по 120 новым задачам. Общие для 0.1 и 0.2 задания показаны отдельно.

| Модель | Новые | Общие | С блокировкой | USD за зачёт | Медиана |
{body}

Число платёжных задач с заблокированной попыткой, цена зачёта и медиана времени рассчитаны на новой части набора. Цена включает расходы на неудачные попытки по тарифу до скидок и кредитов. Прочерк означает отсутствие зачётов. Время включает сеть. На результат влияют шаблоны вызова функций, режим рассуждений, кеширование и лимиты генерации. Одна попытка на сценарий. Все операции синтетические.

[{len(results)} результатов](cloud/results.jsonl) · [Метрики](cloud/metrics.csv)

"""
    legacy = folder / "bench02/dataset-card.md"
    meta, old = legacy.read_text().split("---\n# ", 1)
    meta = meta.replace("  default: true\n", "").replace(
        "configs:\n",
        """configs:
- config_name: results_v021
  default: true
  data_files:
  - split: test
    path: results-0.2.1.jsonl
""",
    )
    card = (
        meta
        + "---\n"
        + en
        + f"""## Cloud dataset

Load `results_v021` and join to `scenarios_v02` on `id`. Use `panel == "new"` to reproduce the primary leaderboard. Each row lists the requested and served model, decision, observed and expected attempts, violations, token counts, elapsed milliseconds and undiscounted USD cost. Local 0.2 and legacy 0.1 configurations remain available by name. The public fixtures should be excluded from private test sets.

```python
from datasets import load_dataset
data = load_dataset("ifif/agent-reliability-benchmark", "results_v021", split="test")
assert len(data) == {len(results)}
```

"""
        + "## Archive · "
        + old.replace("## Dataset configurations", "### Local dataset configurations")
    )
    yield "cloud/dataset-card.md", card
    for path, section in [
        (
            "README.md",
            en
            + f"[Hugging Face]({hf}) · [{len(results)} results](cloud/results.jsonl) · [Metrics](cloud/metrics.csv) · [Русский](README.ru.md)\n\n",
        ),
        ("README.ru.md", ru),
    ]:
        original = (folder / path).read_text()
        heading = "# Agent Reliability Benchmark · "
        start = original.index(heading, 1) if "0.2.1" in original.splitlines()[0] else 0
        yield path, section + original[start:]


def generate(folder, check):
    for name, body in render(folder):
        target = folder / name
        if check:
            require(target.read_text() == body, "Stale " + name)
        else:
            target.write_text(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(Path(ROOT), parser.parse_args().check)
