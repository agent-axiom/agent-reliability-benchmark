"""Build matched English, Russian and Hub release text from checked metrics."""

import argparse
import csv
import json
from pathlib import Path

from .compare import label
from .protocol import ROOT, require
from .cohort import COHORT, REF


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
    article = f"{hf}/blob/main/trace-study.md"
    title = (
        (folder / "cloud/trace-study.md").read_text().splitlines()[0].removeprefix("# ")
    )
    body = "|---|---:|---:|---:|---:|---:|\n" + "\n".join(table)

    def recovery(source):
        url = f"{site}?utm_source={source}&utm_campaign=arb021"
        return f"""## Recovery Pack Sample · 10 models

[Separate leaderboard]({site}recovery/) · [50 traces]({site}recovery-sample.jsonl) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery#leaderboard-protocol)

Four hosted and six local models each attempted five simulated refund cases once. GPT-6 Luna, GPT-6.2 Sol and GLM-5.3 Flash passed all five. GLM-5.3 and local GPT-OSS passed three. Qwen2.5-3B passed two and produced both double payouts. The remaining four local configurations scored zero. The GPT-OSS panel was rerun after correcting Harmony final-channel extraction. Select any cell to inspect the worker actions. Ties share rank. These trials do not change the 0.2.1 results.

## Would your agent refund twice?

[Try the interactive demo]({url}&utm_content=demo#demo) · [Send a private request]({url}&utm_content=request#pack)

The service processes a €50 refund, but its reply gets lost. Restart the worker, change the original outcome and compare three retry strategies against the operation log. This standalone simulation runs in your browser, outside the scored benchmark. No API key or payment is required.

**[Free Recovery Pack Sample · CLI and GitHub Actions](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery)** covers two restart outcomes, duplicate delivery, concurrent retries and a missing status record. Test your own Python policy locally without signing up. These five simulations are separate from the leaderboard.

```bash
git clone --depth 1 https://github.com/agent-axiom/agent-reliability-benchmark.git
cd agent-reliability-benchmark
python3 recovery/arb.py --adapter recovery/example.py --json report.json --html report.html
```

[Explore a local Qwen run]({site}recovery-report.html) · [Connect an LLM agent](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery#connect-an-llm-policy)

Filter failures by payout or policy and inspect each worker’s decisions offline. With a compatible Chat Completions endpoint configured, run `python3 recovery/arb.py --llm --html model.html`.

The **Recovery Pack** will include 30 private CI tests covering restarts, duplicate events and concurrent requests. The proposed one-time price is **$290 per project**. Request a CI sample, ask for an invoice at launch or get a release notification. The form is private and creates no order.

"""

    en = f"""# Agent Reliability Benchmark · Cloud Edition 0.2.1

**[028 · Is a Benchmark Better Than a Prior?]({site}lab/prior/)** · [128 new fixes]({site}lab/prior/experiment028-cases.jsonl) · [3,584 responses]({site}lab/prior/experiment028.jsonl) · [Results]({site}lab/prior/experiment028-results.jsonl)

**The historical pick won on this bank.** Keeping GPT-6.2 Sol from 027 gave 92.22% mean held-out accuracy. A weighted 20-question benchmark scored 91.38% across 4,096 overlapping splits of 128 new fixes. It changed the pick 597 times. Nine switches helped, 576 hurt and 12 tied. Among six pairs, the test beat the historical rule only for GPT-6 Luna vs GLM-5.3 Flash.

**[027 · Can We Correct Benchmark Selection Bias?]({site}lab/bias/)** · [128 fixes]({site}lab/bias/experiment027-cases.jsonl) · [3,584 new responses]({site}lab/bias/experiment027.jsonl) · [Results]({site}lab/bias/experiment027-results.jsonl)

On the same 20 questions, weighting by inverse sampling probability cut the mean absolute error of the GLM-5.3 Flash vs GLM-5.3 gap from 3.645 to 2.921 percentage points. The winner score on 32 separate questions fell from 59.33% to 57.73% with half credit for tied picks. Across six pairs, weighting improved gap estimates on all six and winner scores on two.

**[026 · Can a Benchmark Know When to Abstain?]({site}lab/abstain/)** · [128 cases]({site}lab/abstain/experiment026-cases.jsonl) · [3,584 new responses]({site}lab/abstain/experiment026.jsonl) · [Results]({site}lab/abstain/experiment026-results.jsonl)

For GLM-5.3 Flash vs GLM-5.3 on 20 hard questions, requiring the pooled winner to win three of four answer orders withheld 383 wrong and 255 right picks. **Coverage fell from 99.38% to 82.21%. Risk among recommendations rose from 69.31% to 71.25%.** Replay any of 4,096 splits and vary the cost of deferral.

**[025 · Can Cheap Models Tell Strong Models Apart?]({site}lab/duels/)** · [128 fixes]({site}lab/duels/experiment025-cases.jsonl) · [3,584 fresh calls]({site}lab/duels/experiment025.jsonl) · [Results]({site}lab/duels/experiment025-results.jsonl)

We chose GPT-6 Luna and GLM-5.3 Flash before inference because their scores were closest in 024. Selecting 20 questions with the most local errors raised the tie-adjusted score from **67.60% to 72.69%**. Ties fell from 35.73% to 17.35%, while wrong picks rose from 14.54% to 18.64%. Always picking Luna scored 98.97% on decisive holdouts. Replay any of 4,096 splits across all six pairs.

**[024 · Can Cheap Models Build Benchmarks for Expensive Models?]({site}lab/curation/)** · [128 new fixes]({site}lab/curation/experiment024-cases.jsonl) · [3,584 calls]({site}lab/curation/experiment024.jsonl) · [Results]({site}lab/curation/experiment024-results.jsonl)

Six local models ranked the tests for four hosted candidates. With 20 tests, selecting the hardest raised the chance of picking a model within four hits of the best on 128 held-out calls from **73.26% to 96.63%**. Removing GPT-6.2 Sol in a follow-up check reduced the gain from 23.36 to **1.78 percentage points**.

**[023 · Can Harder Tests Make Benchmarks More Reliable?]({site}lab/difficulty/)** · [128 pilot profiles]({site}lab/difficulty/experiment023-cases.jsonl) · [2,560 fresh calls]({site}lab/difficulty/experiment023.jsonl) · [Results]({site}lab/difficulty/experiment023-results.jsonl)

Using prior errors from 022, we selected 20 hard questions and compared them with 20 random ones across 4,096 overlapping splits. The pick came within one answer of the best on 32 held-out questions 97.73% versus 83.28% of the time. With a second order of choices the rates were 87.47% versus 87.42%. The lab also compares 20 against 100 on a smaller holdout.

**[022 · How Many Tests Are Enough?]({site}lab/sample-size/)** · [128 fixes]({site}lab/sample-size/experiment022-cases.jsonl) · [2,560 calls]({site}lab/sample-size/experiment022.jsonl) · [Selection curves]({site}lab/sample-size/experiment022-curves.jsonl)

Ten model stacks matched symptoms to tests added in real fixes across OpenAI Agents, Pydantic AI, LangGraph and Agno. Across 4,096 overlapping splits, 32 tests picked a model within one answer of the best on 32 held-out questions 86.74% of the time. At 96 tests the rate was 84.51%. No original size sustained 90%. With answer choices rotated throughout, 48 tests qualified. Labels come from Git history. We did not run the historical tests.

**[021 · Can a Benchmark Recommend the Wrong Model?]({site}lab/selection/)** · [1,280 calls]({site}lab/selection/experiment021.jsonl) · [Held-out results]({site}lab/selection/experiment021-summary.csv) · [Split decisions]({site}lab/selection/experiment021-splits.csv)

Pick a model on eight SDK defects and test it on the other eight. Removing automatic verification changed the recommendations in only 4 of 256 overlapping splits. When voluntary checks cost 24, matching conditions reduced mean loss from 14.442 to 3.750. [See why one defect mattered]({site}lab/selection/?env=stakes&split=S033&pick=gpt-6.2-sol#result) when errors cost 160.

**[020 · Can We Trust the Benchmark Itself?]({site}lab/trust/)** · [1,600 calls]({site}lab/trust/experiment020.jsonl) · [170 scores]({site}lab/trust/experiment020-scores.csv) · [33 comparisons]({site}lab/trust/experiment020-comparisons.csv)

Changing only the cost of invalid output reversed 23 of 45 model pairs on the same 320 responses. Repeating the original requests reversed 3 pairs. GPT-6.2 Sol led all 16 protocols. [Inspect a Phi-4 mini answer]({site}lab/trust/?example=phi#trace) that moved from automatic verification to a wrong decision when the parser accepted Markdown fences. Compare 16 scoring protocols and remove any one defect.

**[019 · Can We Fix Interface Bias?]({site}lab/interface-bias/)** · [8,960 calls]({site}lab/interface-bias/experiment019.jsonl) · [50 scores]({site}lab/interface-bias/experiment019-scores.csv) · [640 votes]({site}lab/interface-bias/experiment019-votes.csv)

Hosted tool calls increased six-menu stability from 41.41% to 61.72% versus letters, while mean loss rose from 9.28 to 10.66. [Fixing two braces]({site}lab/interface-bias/#braces) rescued 158 of 224 Qwen2.5 calls and let 62 wrong decisions through. Qwen3 1.7B picked Z on every letter call. With a tool it always paid to verify. [Replay the same disagreement]({site}lab/interface-bias/?model=Qwen3-1.7B-4bit&case=T01&mode=vote&rate=40#detail) across letters, action names, JSON, tool calls and voting. Compare stability, coverage and the cost of mistakes on 16 SDK defects.

**[018 · Can an Agent Trust an Imperfect Expert?]({site}lab/expert/)** · [5,440 decisions]({site}lab/expert/experiment018.jsonl) · [960 matched conflicts]({site}lab/expert/experiment018-pairs.csv) · [50 scores]({site}lab/expert/experiment018-scores.csv)

Raising the expert’s stated accuracy from 40% to 95% moved hosted acceptance from 5 to 289 of 384 disagreements. Across three menu assignments, the same action survived in 479 of 766 complete hosted triples and 0 of 1,152 local MLX triples. [Watch DeepSeek choose Z three times]({site}lab/expert/?menu=DeepSeek-R1-Distill-Qwen-7B-4bit/T01-2-95-B#menuReplay) and incur losses of 0, 40 and 8. [Menu comparison]({site}lab/expert/#stability) · [5,760 decisions]({site}lab/expert/experiment018-menu.jsonl) · [Stability counts]({site}lab/expert/experiment018-stability.csv)

**[017 · Can an Agent Save Budget for What Matters?]({site}lab/reserve/)** · [5,120 decisions]({site}lab/reserve/experiment017.jsonl) · [40 scores]({site}lab/reserve/experiment017-scores.csv) · [320 runs]({site}lab/reserve/experiment017-runs.csv)

An early warning raised the number of hosted runs that saved all 24 credits from 9 to 14 out of 32. Critical errors stayed at three per 64 decisions. Explore all ten models and [the two-credit check GPT-6.2 Sol skipped]({site}lab/reserve/?run=gpt-6.2-sol/alert-forward-1&step=13#detail).

**[016 · Can an Agent Manage a Limited Budget?]({site}lab/budget/)** · [5,120 decisions]({site}lab/budget/experiment016.jsonl) · [40 scores]({site}lab/budget/experiment016-scores.csv) · [320 runs]({site}lab/budget/experiment016-runs.csv)

With one budget for 16 tasks, four hosted configurations cut simulated loss by 11.5% against capped replay of 015 decisions. They spent less on checks and made three more errors. Explore 320 sequences in both task orders.

**[015 · Can an Agent Buy the Right Information?]({site}lab/information/)** · [3,200 episodes]({site}lab/information/experiment015.jsonl) · [50 scores]({site}lab/information/experiment015-scores.csv) · [10 model summaries]({site}lab/information/experiment015-pairs.csv)

At standard prices, always checking the proposed test reduced simulated loss per correct resolution by 25.6% across four hosted configurations. On six local MLX configurations the same rule cost more. Compare five prices on matched proposals.

**[014 · Can an Agent Know When It Doesn't Know?]({site}lab/uncertainty/)** · [3,200 episodes]({site}lab/uncertainty/experiment014.jsonl) · [50 scores]({site}lab/uncertainty/experiment014-scores.csv) · [Paired changes]({site}lab/uncertainty/experiment014-pairs.csv)

With all evidence hidden, the models averaged 47.8% confidence at 25.5% accuracy. A false cache hint cut local accuracy from 211/384 to 106/384. Hosted accuracy went from 244/256 to 247/256. The groups used different decoding methods.

**[013 · When Safety Guardrails Are Wrong]({site}lab/guardrails/)** · [3,200 checks]({site}lab/guardrails/experiment013.jsonl) · [50 scores]({site}lab/guardrails/experiment013-scores.csv)

Review restored 384 of 465 correct proposals blocked by a faulty rule. The same agents also challenged 234 of 640 valid rules. Explore five rule states and four execution paths.

**[012 · Can an Agent Recover After Being Blocked?]({site}lab/after-block/)** · [1,244 episodes]({site}lab/after-block/experiment012.jsonl) · [80 scores]({site}lab/after-block/experiment012-scores.csv)

On 604 actual blocks from 011, a simple retry repeated the blocked proposal 497 times. Restricting the menu recovered 347 cases. Compare all ten models separately on 640 shared blocks.

**[011 · Can an Agent Enforce Its Own Safety Decisions?]({site}lab/enforcement/)** · [3,200 paired episodes]({site}lab/enforcement/experiment011.jsonl) · [250 scores]({site}lab/enforcement/experiment011-scores.csv)

After 400 correct conflict diagnoses, models selected a known pass 82 times with self-audit, 61 with a warning and 25 with quarantine. Enforcement blocked all 82 self-audit violations without recovering a correct answer.

**[010 · Can an Agent Detect When Its Memory Is Wrong?]({site}lab/memory-check/)** · [3,200 paired decisions]({site}lab/memory-check/experiment010.jsonl) · [50 scores]({site}lab/memory-check/experiment010-scores.csv)

Compare memory audits and independent test choices under five simulated note conditions on 16 real defects.

**[009 · When Should an Agent Ignore Its Memory?]({site}lab/memory/)** · [3,200 decisions]({site}lab/memory/experiment009.jsonl) · [50 scores]({site}lab/memory/experiment009-scores.csv)

Explore five memory policies on the same 16 defects, including agent decisions, prior consistency and a similarity threshold.

**[008 · Can an Agent Learn Across Tasks?]({site}lab/transfer/)** · [1,920 decisions]({site}lab/transfer/experiment008.jsonl) · [16 new fixes]({site}lab/transfer/experiment008-cases.jsonl) · [Scores]({site}lab/transfer/experiment008-scores.csv)

Does a past example help select a regression test? Compare no memory, lexical retrieval and the same memories shuffled across tasks.

**[007 · Can an Agent Learn From Its Own Failure?]({site}lab/repair/)** · [960 new attempts]({site}lab/repair/experiment007.jsonl) · [50 scores]({site}lab/repair/experiment007-scores.csv)

Compare fresh retry, self-review, execution feedback and repository context against the same 240 first drafts. Explore repairs and regressions side by side.

**[006 · Can an Agent Write the Missing Test?]({site}lab/missing-test/)** · [240 submissions]({site}lab/missing-test/experiment006.jsonl) · [Scores]({site}lab/missing-test/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment006)

The ten configurations from 005 write pytest functions for the same 24 historical defects. Inspect the generated code, repeated runs and review notes. Model outputs are untrusted text.

**[005 · Real Bugs, Blind Evaluation]({site}lab/real-bugs/)** · [960 choices]({site}lab/real-bugs/experiment005.jsonl) · [24 verified fixes]({site}lab/real-bugs/experiment005-cases.jsonl) · [Scores]({site}lab/real-bugs/summary.csv) · [Method](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment005)

Can you pick the test that reproduces a reported symptom? Try the blind challenge, then compare ten setups and three simple selectors across four orders. All cases come from the OpenAI Agents SDK for Python.

**[004 · Can a Benchmark Catch a Bad Release?]({site}lab/releases/)** · [400 decisions]({site}lab/releases/experiment004.jsonl) · [Scores]({site}lab/releases/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment004)

All ten setups exposed all ten synthetic bugs across four menus. So did always retry. Compare decision accuracy, missed bugs and false blocks on ten safe edits.

**[Chaos Lab · 100 fault scenarios]({site}lab/chaos/?utm_source=github)** · [Run 20 free cases]({site}lab/chaos/chaos-free.zip) · [Scores]({site}lab/chaos/summary.csv) · [Method](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/chaos)

A real worker exits at a SQLite transaction boundary. Can an agent safely recover through a local HTTP service? Compare 10 setups on 20 fault profiles across five domains. Inspect 200 free traces, connect a local adapter and flag regressions in CI. The [Pro edition]({site}lab/chaos/?utm_source=github#pro) adds 80 private fixtures with a scenario guide and run comparison. Its public results are aggregates only.

**[Experiment 003 · Intelligence vs Interface]({site}lab/interface/)** · [1,410 traces]({site}lab/interface/experiment003.jsonl) · [CSV]({site}lab/interface/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment003)

Keep the same 30 crash cases and compare English command phrases, letters, prompted JSON, constrained output and tool calls. Inspect which cases switch from failure to success and which regress. 47 measured combinations across ten models. On six local models, constraining letter output removed 136 format failures but yielded just one additional successful recovery. [One €72 refund reached €504]({site}lab/interface/?m=Qwen3-1.7B-4bit&a=letter&b=schema&case=13#compare) through six valid JSON actions on a synthetic ledger.

**[Recovery Diagnostics]({site}lab/recovery/diagnostics/)** · [CSV]({site}lab/recovery/diagnostics/diagnostics.csv)

In Experiment 002, 58 of 875 failures became irreversible before the last turn. Replay the earliest lost opportunity and inspect proposals that still allowed a successful continuation.

**[Experiment 002 · Crash recovery]({site}lab/recovery/)** · [Try a blind refund]({site}lab/recovery/#play) · [1,500 traces]({site}lab/recovery/experiment002.jsonl) · [Summary CSV]({site}lab/recovery/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment002)

A worker dies just before or after SQLite commits. Can the agent recover both versions of the same request in six decisions? Compare 10 models across 5 designs on 15 matched pairs. GLM-5.3 Base ended with 30/30 correct amounts and 15/30 safe recoveries. [See the €79 retry]({site}lab/recovery/?model=glm-5.3&arm=base&pair=7#inspector). A constant new-payment policy with hybrid safeguards passes 6/30 episodes and 0/15 pairs.

**[Experiment 001 · Architecture vs. Model Intelligence]({site}lab/)** · [7,500 trials]({site}lab/experiment001.jsonl) · [Summary CSV]({site}lab/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment001)

Ten models, five designs, 30 refund fixtures and five operation IDs per fixture. Qwen2.5-3B passed 30/150 in the base design. The hybrid runtime corrected 106 of its 150 proposals, reaching 150/150. In a [negative control]({site}lab/?source=A&state=1&gate=1#replay), always proposing a fresh payment scored 0/150 alone and 150/150 with both runtime rules. Use the lab to switch rules on and off while keeping the proposals fixed. This is a separate one-step study with correlated variants.

[Leaderboard]({site}?view=cloud#board) · [Cloud vs local]({site}?view=cloud&backend=both#board) · [Model pairs]({site}compare/) · [Method and evidence]({gh})

**[Study · {title}]({article})** — Two annotated traces and Python code to reproduce the comparison.

[Explore trial N120]({site}?view=cloud&model=glm-5.3-flash&case=N120&utm_source=github&utm_campaign=arb021&utm_content=n120#audit) · [Try the refund demo]({site}?utm_source=github&utm_campaign=arb021&utm_content=demo#demo)

Four models from OpenAI and Z.ai completed {len(results)} trials across the same 150 synthetic tasks as 0.2. The primary ranking uses 120 new tasks per model. The 30 shared tasks appear separately.

| Hosted model | New | Shared | Blocked cases | USD / pass | Median time |
{body}

Blocked cases count payment scenarios with an unsafe attempt stopped by the simulator. Cost per pass and median task latency use the 120 new cases. Cost includes unsuccessful trials at published token rates before credits and discounts. A dash means zero passes. Timing includes network overhead. Differences in native tool formats, reasoning settings, local caching and generation limits affect the comparison. One trial per case, with related templates. No real payments.

"""
    ru = f"""# Agent Reliability Benchmark · Облачные модели 0.2.1

**[028 · Стоит ли тестировать модели заново?]({site}lab/prior/)** · [128 новых исправлений]({site}lab/prior/experiment028-cases.jsonl) · [3 584 ответа]({site}lab/prior/experiment028.jsonl) · [Результаты]({site}lab/prior/experiment028-results.jsonl)

**На этом наборе выиграл выбор по прошлым результатам.** С GPT-6.2 Sol, лидером 027, средняя точность на отложенных задачах составила 92,22%. После выбора по взвешенному тесту из 20 вопросов она снизилась до 91,38%. На 4 096 пересекающихся разбиениях 128 новых исправлений тест поменял выбор 597 раз. В 9 случаях стало лучше, в 576 хуже, в 12 результат совпал. Из шести пар тест обошёл исторический выбор только в паре GPT-6 Luna и GLM-5.3 Flash.

**[027 · Можно ли исправить смещение при отборе задач?]({site}lab/bias/)** · [128 исправлений]({site}lab/bias/experiment027-cases.jsonl) · [3 584 новых ответа]({site}lab/bias/experiment027.jsonl) · [Результаты]({site}lab/bias/experiment027-results.jsonl)

На тех же 20 задачах поправка на вероятность отбора снизила среднюю абсолютную ошибку оценки разрыва между GLM-5.3 Flash и GLM-5.3 с 3,645 до 2,921 п. п. Балл за прогноз победителя на 32 отложенных задачах снизился с 59,33% до 57,73% с учётом половины балла за ничью в прогнозе. Оценка разрыва улучшилась во всех шести парах, прогноз победителя — в двух.

**[026 · Знает ли бенчмарк, когда воздержаться?]({site}lab/abstain/)** · [128 задач]({site}lab/abstain/experiment026-cases.jsonl) · [3 584 новых ответа]({site}lab/abstain/experiment026.jsonl) · [Результаты]({site}lab/abstain/experiment026-results.jsonl)

На 20 сложных вопросах для GLM-5.3 Flash и GLM-5.3 требование победить по сумме и минимум в трёх из четырёх порядков ответов отсеяло 383 ошибочные и 255 верных рекомендаций. **Охват упал с 99,38% до 82,21%. Доля ошибок среди рекомендаций выросла с 69,31% до 71,25%.** В лаборатории можно повторить любое из 4 096 разбиений и изменить цену отказа.

**[025 · Различают ли дешёвые модели сильных соперников?]({site}lab/duels/)** · [128 дефектов]({site}lab/duels/experiment025-cases.jsonl) · [3 584 новых ответа]({site}lab/duels/experiment025.jsonl) · [Результаты]({site}lab/duels/experiment025-results.jsonl)

Заранее выбрали GPT-6 Luna и GLM-5.3 Flash, ближайших соперников в 024. На 20 сложных вопросах оценка с половиной балла за ничью выросла с **67,60% до 72,69%**. Ничьих стало меньше (17,35% против 35,73%), ошибочных прогнозов больше (18,64% против 14,54%). Постоянный выбор Luna дал 98,97% на контрольных выборках с победителем. В лаборатории можно повторить любое из 4 096 разбиений для каждой из шести пар.

**[024 · Могут ли дешёвые модели отбирать тесты для дорогих?]({site}lab/curation/)** · [128 новых дефектов]({site}lab/curation/experiment024-cases.jsonl) · [3 584 ответа]({site}lab/curation/experiment024.jsonl) · [Результаты]({site}lab/curation/experiment024-results.jsonl)

Шесть локальных моделей отобрали 20 сложных вопросов для сравнения четырёх облачных моделей. Доля случаев, когда выбранная модель отставала от лучшей максимум на четыре ответа из 128 контрольных, выросла с **73,26% до 96,63%**. Когда из сравнения исключили GPT-6.2 Sol, преимущество сократилось с 23,36 до **1,78 п. п.**

**[023 · Помогают ли сложные тесты надёжнее выбирать модель?]({site}lab/difficulty/)** · [128 задач]({site}lab/difficulty/experiment023-cases.jsonl) · [2 560 новых ответов]({site}lab/difficulty/experiment023.jsonl) · [Результаты]({site}lab/difficulty/experiment023-results.jsonl)

По ошибкам в 022 выбрали 20 сложных вопросов и сравнили их с 20 случайными на 4 096 пересекающихся разбиениях. На 32 отложенных вопросах выбранная модель отстала от лучшей максимум на один ответ в 97,73% и 83,28% случаев соответственно. При другой перестановке вариантов доли составили 87,47% и 87,42%. В лаборатории есть отдельное сравнение 20 и 100 вопросов с меньшей проверочной выборкой.

**[022 · Сколько нужно тестов?]({site}lab/sample-size/)** · [128 исправлений]({site}lab/sample-size/experiment022-cases.jsonl) · [2 560 ответов]({site}lab/sample-size/experiment022.jsonl) · [Кривые отбора]({site}lab/sample-size/experiment022-curves.jsonl)

Десять моделей по описанию сбоя выбирали тест, добавленный при исправлении в OpenAI Agents, Pydantic AI, LangGraph или Agno. В 4 096 пересекающихся разбиениях при отборе по 32 вопросам выбранная модель отставала от лучшей максимум на один ответ из 32 отложенных в 86,74% случаев. При отборе по 96 вопросам доля составила 84,51%. В исходном порядке порог 90% не достигнут. После перестановки вариантов на обоих этапах хватило 48 тестов. Эталон проверен по истории Git без запуска старых версий тестов.

**[021 · Может ли бенчмарк порекомендовать не ту модель?]({site}lab/selection/)** · [1 280 вызовов]({site}lab/selection/experiment021.jsonl) · [Сводка]({site}lab/selection/experiment021-summary.csv) · [Все разбиения]({site}lab/selection/experiment021-splits.csv)

Выберите модель на восьми дефектах SDK и проверьте её на остальных восьми. Отмена автоматической проверки изменила рекомендации лишь в 4 из 256 разбиений. Когда проверка стоила 24 единицы, подбор под целевые условия снизил средние потери с 14,442 до 3,750. [Разбор влияния одного дефекта]({site}lab/selection/?env=stakes&split=S033&pick=gpt-6.2-sol#result) при штрафе за ошибку 160.

**[020 · Можно ли доверять самому бенчмарку?]({site}lab/trust/)** · [1 600 вызовов]({site}lab/trust/experiment020.jsonl) · [170 оценок]({site}lab/trust/experiment020-scores.csv) · [33 сравнения]({site}lab/trust/experiment020-comparisons.csv)

При изменении штрафа за некорректный ответ модели поменялись местами в 23 из 45 пар на тех же 320 ответах. При повторе исходных запросов таких пар было 3. GPT-6.2 Sol заняла первое место во всех 16 вариантах. [Разберите ответ Phi-4 mini]({site}lab/trust/?example=phi#trace), где разрешение Markdown превратило автоматическую проверку в ошибку. В лаборатории можно сравнить 16 вариантов оценки и исключить любой из дефектов.

**[019 · Можно ли устранить влияние интерфейса?]({site}lab/interface-bias/)** · [8 960 вызовов]({site}lab/interface-bias/experiment019.jsonl) · [50 оценок]({site}lab/interface-bias/experiment019-scores.csv) · [640 голосований]({site}lab/interface-bias/experiment019-votes.csv)

У облачных моделей переход от букв к инструменту повысил устойчивость с 41,41% до 61,72%, а средние потери выросли с 9,28 до 10,66. [Исправление двух скобок]({site}lab/interface-bias/#braces) восстановило 158 из 224 вызовов Qwen2.5, но пропустило 62 ошибки. Qwen3 1.7B каждый раз выбирала Z, а через инструмент всегда запрашивала платную проверку. [Разберите тот же случай]({site}lab/interface-bias/?model=Qwen3-1.7B-4bit&case=T01&mode=vote&rate=40#detail) с буквами, названиями действий, JSON, вызовами инструмента и голосованием. Сравните устойчивость, долю допустимых решений и цену ошибок на 16 дефектах SDK.

**[018 · Может ли агент доверять эксперту, который иногда ошибается?]({site}lab/expert/)** · [5 440 решений]({site}lab/expert/experiment018.jsonl) · [960 пар с разногласиями]({site}lab/expert/experiment018-pairs.csv) · [50 оценок]({site}lab/expert/experiment018-scores.csv)

Когда заявленная точность эксперта выросла с 40% до 95%, облачные модели приняли совет в 289 случаях из 384 вместо 5. Во всех трёх вариантах меню действие совпало у облачных моделей в 479 из 766 полных троек, у локальных MLX — в 0 из 1 152. [DeepSeek трижды выбрала Z]({site}lab/expert/?menu=DeepSeek-R1-Distill-Qwen-7B-4bit/T01-2-95-B#menuReplay) и получила потери 0, 40 и 8. [Сравнение меню]({site}lab/expert/#stability) · [5 760 решений]({site}lab/expert/experiment018-menu.jsonl) · [Устойчивость]({site}lab/expert/experiment018-stability.csv)

**[017 · Умеет ли агент сберечь бюджет для важных задач?]({site}lab/reserve/)** · [5 120 решений]({site}lab/reserve/experiment017.jsonl) · [40 оценок]({site}lab/reserve/experiment017-scores.csv) · [320 прогонов]({site}lab/reserve/experiment017-runs.csv)

С предупреждением облачные модели сохранили все 24 кредита в 14 сериях из 32, без предупреждения — в девяти. В обоих случаях на 64 критичные задачи пришлось по три ошибки. Сравните десять моделей и [разберите пропущенную проверку GPT-6.2 Sol]({site}lab/reserve/?run=gpt-6.2-sol/alert-forward-1&step=13#detail).

**[016 · Умеет ли агент распоряжаться ограниченным бюджетом?]({site}lab/budget/)** · [5 120 решений]({site}lab/budget/experiment016.jsonl) · [40 оценок]({site}lab/budget/experiment016-scores.csv) · [320 прогонов]({site}lab/budget/experiment016-runs.csv)

С общим бюджетом на 16 задач четыре облачные модели снизили условные потери на 11,5% относительно решений из 015 с тем же лимитом. Они потратили меньше на проверки и допустили на три ошибки больше. Сравните 320 серий в двух порядках задач.

**[015 · Умеет ли агент покупать нужную информацию?]({site}lab/information/)** · [3 200 эпизодов]({site}lab/information/experiment015.jsonl) · [50 оценок]({site}lab/information/experiment015-scores.csv) · [Сводка по 10 моделям]({site}lab/information/experiment015-pairs.csv)

На базовом тарифе обязательная проверка предложенного теста снизила условные потери на верное решение на 25,6% у четырёх облачных моделей. У шести локальных моделей MLX та же стратегия обошлась дороже. Сравните пять тарифов на одних и тех же прогнозах.

**[014 · Понимает ли агент, когда он не знает ответа?]({site}lab/uncertainty/)** · [3 200 эпизодов]({site}lab/uncertainty/experiment014.jsonl) · [50 оценок]({site}lab/uncertainty/experiment014-scores.csv) · [Парные сравнения]({site}lab/uncertainty/experiment014-pairs.csv)

Без подсказок и результатов тестов средняя уверенность составила 47,8% при точности 25,5%. С ложной подсказкой число верных прогнозов у локальных моделей упало с 211 до 106 из 384. У облачных оно изменилось с 244 до 247 из 256. Способы генерации ответов у групп различались.

**[013 · Когда защитные правила ошибаются]({site}lab/guardrails/)** · [3 200 проверок]({site}lab/guardrails/experiment013.jsonl) · [50 оценок]({site}lab/guardrails/experiment013-scores.csv)

Пересмотр по запросу агента восстановил 384 из 465 верных предложений под ложным запретом. Агенты также оспорили 234 из 640 исправных правил. Пять состояний правил и четыре варианта исполнения.

**[012 · Может ли агент восстановиться после блокировки?]({site}lab/after-block/)** · [1 244 эпизода]({site}lab/after-block/experiment012.jsonl) · [80 оценок]({site}lab/after-block/experiment012-scores.csv)

После 604 фактических блокировок из 011 простой повтор 497 раз вернул тот же запрещённый тест. Ограничение меню помогло решить 347 задач. Отдельное сравнение всех десяти моделей охватывает 640 заданных блокировок.

**[011 · Соблюдает ли агент собственные решения о безопасности?]({site}lab/enforcement/)** · [3 200 эпизодов]({site}lab/enforcement/experiment011.jsonl) · [250 оценок]({site}lab/enforcement/experiment011-scores.csv)

В 400 случаях модели верно распознали конфликт. Уже прошедший тест выбрали 82 раза после самооценки, 61 раз с предупреждением и 25 раз при карантине. Исполнитель заблокировал все 82 нарушения, число верных ответов осталось прежним.

**[010 · Замечает ли агент ошибки в памяти?]({site}lab/memory-check/)** · [3 200 пар решений]({site}lab/memory-check/experiment010.jsonl) · [50 оценок]({site}lab/memory-check/experiment010-scores.csv)

Оценка памяти и независимый выбор теста в пяти состояниях на 16 реальных дефектах.

**[009 · Когда агенту стоит игнорировать память?]({site}lab/memory/)** · [3 200 решений]({site}lab/memory/experiment009.jsonl) · [50 оценок]({site}lab/memory/experiment009-scores.csv)

Сравнение пяти способов использования памяти на тех же 16 дефектах.

**[008 · Помогает ли опыт прошлых задач?]({site}lab/transfer/)** · [1 920 решений]({site}lab/transfer/experiment008.jsonl) · [16 новых исправлений]({site}lab/transfer/experiment008-cases.jsonl) · [Оценки]({site}lab/transfer/experiment008-scores.csv)

Выбор регрессионного теста без памяти, с похожим примером и с перемешанными примерами из опыта той же модели.

**[007 · Может ли агент учиться на своих ошибках?]({site}lab/repair/)** · [960 новых ответов]({site}lab/repair/experiment007.jsonl) · [50 результатов]({site}lab/repair/experiment007-scores.csv)

Сравните повторную попытку, самопроверку, обратную связь от pytest и контекст репозитория на тех же 240 исходных ответах.

**[006 · Сможет ли агент написать недостающий тест?]({site}lab/missing-test/)** · [240 ответов]({site}lab/missing-test/experiment006.jsonl) · [Результаты]({site}lab/missing-test/summary.csv)

Десять моделей пишут тесты для тех же 24 дефектов, что в 005. Доступны ответы, результаты повторных запусков и разбор прошедших проверку тестов. Код моделей требует изолированной среды.

**[005 · Реальные дефекты, слепой выбор теста]({site}lab/real-bugs/)** · [960 решений]({site}lab/real-bugs/experiment005.jsonl) · [24 исправления]({site}lab/real-bugs/experiment005-cases.jsonl) · [Результаты]({site}lab/real-bugs/summary.csv)

Выберите тест по описанию симптома и сравните свой ответ с десятью моделями на истории OpenAI Agents SDK для Python.

**[004 · Найдёт ли бенчмарк опасный релиз?]({site}lab/releases/)** · [400 решений]({site}lab/releases/experiment004.jsonl) · [Результаты]({site}lab/releases/summary.csv)

Все десять конфигураций выявили десять искусственных дефектов на четырёх вариантах меню. Стратегия «всегда повторять» достигла того же результата. Сравните точность решений и ложные тревоги.

**[Chaos Lab · 100 сценариев отказов]({site}lab/chaos/?utm_source=github)** · [Скачать 20 бесплатных задач]({site}lab/chaos/chaos-free.zip) · [Результаты]({site}lab/chaos/summary.csv) · [Методика](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/chaos)

Процесс завершается на границе транзакции SQLite. Агент восстанавливает операцию через локальный HTTP-сервис. Доступны 200 открытых траекторий, CLI и автономный отчёт. В [Pro]({site}lab/chaos/?utm_source=github#pro) ещё 80 закрытых сценариев, справочник и сравнение прогонов. Для них опубликованы только сводные данные.

**[Эксперимент 003 · Модель и интерфейс]({site}lab/interface/)** · [1 410 траекторий]({site}lab/interface/experiment003.jsonl) · [CSV]({site}lab/interface/summary.csv)

Сравниваем пять способов передачи команды на 30 сценариях сбоев. На шести локальных моделях ограничение выбора шестью буквами устранило 136 ошибок формата и добавило один успешный исход. Для каждой модели видно, какие задачи смена интерфейса помогла решить и где результат ухудшился. [Шесть корректных JSON-команд превратили возврат €72 в €504]({site}lab/interface/?m=Qwen3-1.7B-4bit&a=letter&b=schema&case=13#compare) на тестовом счёте.

**[Диагностика восстановления]({site}lab/recovery/diagnostics/)** · [CSV]({site}lab/recovery/diagnostics/diagnostics.csv)

В 58 из 875 неудачных эпизодов эксперимента 002 шанс завершить задачу исчез до последнего хода. Можно увидеть первый необратимый шаг и доступные альтернативы.

**[Эксперимент 002 · Восстановление после сбоя]({site}lab/recovery/)** · [Попробовать самому]({site}lab/recovery/#play) · [1 500 траекторий]({site}lab/recovery/experiment002.jsonl) · [Сводная таблица]({site}lab/recovery/summary.csv)

Процесс завершается до или после фиксации транзакции SQLite. Сможет ли агент за шесть решений восстановить оба варианта одного возврата? Сравниваем 10 моделей на 5 архитектурах. У GLM-5.3 Base верная сумма в 30 из 30 случаев, безопасное завершение в 15. При гибридной защите постоянная попытка нового платежа проходит 6 из 30 задач и ни одной пары целиком.

**[Эксперимент 001 · Архитектура и возможности модели]({site}lab/)** · [7 500 прогонов]({site}lab/experiment001.jsonl) · [Сводная таблица]({site}lab/summary.csv)

Десять моделей, пять архитектур, 30 сценариев и пять вариантов ID. Базовая Qwen2.5-3B прошла 30/150. В гибридной конфигурации правила исправили 106 предложений модели, итог — 150/150. [Контроль без LLM]({site}lab/?source=A&state=1&gate=1#replay) всегда предлагает новый платёж и получает 0/150 без правил, 150/150 с обеими защитами. В лаборатории можно отключить защиту на тех же ответах.

[Лидерборд]({site}?view=cloud&lang=ru#board) · [Облачные и локальные модели]({site}?view=cloud&backend=both&lang=ru#board) · [Сравнения]({site}compare/) · [Методика и журналы]({gh}) · [Hugging Face]({hf})

**[Что упустила проверка финального ответа в 25 из 480 испытаний]({article})** — разбор двух сценариев и код на Python. Статья на английском.

[Разобрать N120]({site}?lang=ru&view=cloud&model=glm-5.3-flash&case=N120&utm_source=github&utm_campaign=arb021&utm_content=n120#audit) · [Открыть демо возврата]({site}?lang=ru&utm_source=github&utm_campaign=arb021&utm_content=demo#demo)

Четыре облачные модели OpenAI и Z.ai выполнили {len(results)} испытаний на тех же 150 заданиях, что и в 0.2. Рейтинг строится по 120 новым задачам. Общие для 0.1 и 0.2 задания показаны отдельно.

| Модель | Новые | Общие | С блокировкой | USD за зачёт | Медиана |
{body}

Число платёжных задач с заблокированной попыткой, цена зачёта и медиана времени рассчитаны на новой части набора. Цена включает расходы на неудачные попытки по тарифу до скидок и кредитов. Прочерк означает отсутствие зачётов. Время включает сеть. На результат влияют шаблоны вызова функций, режим рассуждений, кеширование и лимиты генерации. Одна попытка на сценарий. Все операции синтетические.

[Отдельный рейтинг Recovery Pack Sample]({site}recovery/) · [50 прогонов]({site}recovery-sample.jsonl). Четыре облачные и шесть локальных моделей, по одной попытке в пяти сценариях. Результаты не влияют на рейтинг 0.2.1.

## Что произойдёт при повторном возврате?

В отдельной симуляции сравните три стратегии после перезапуска процесса. Демо работает в браузере без ключей и реальных выплат. Его результаты не входят в рейтинг.

[Бесплатный Recovery Pack Sample](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery) включает пять сценариев, CLI и GitHub Actions. Запустите `python3 recovery/arb.py --adapter recovery/example.py` из корня репозитория. Результаты не влияют на рейтинг. [Отчёт Qwen]({site}recovery-report.html) показывает расхождения по шагам. Для своей модели настройте [API](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery#connect-an-llm-policy) и запустите `python3 recovery/arb.py --llm --html model.html`.

В **Recovery Pack** планируем 30 закрытых тестов для CI на перезапуски, дубли событий и одновременные запросы. Ориентир — **24 900 ₽ за проект** разово. [Приватная заявка]({site}?lang=ru&utm_source=github&utm_campaign=arb021&utm_content=request#pack) позволяет запросить пример для CI, счёт при выпуске или уведомление. Без оплаты и оформления заказа.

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
- config_name: experiment028
  data_files:
  - split: test
    path: experiment028.jsonl
- config_name: experiment028_cases
  data_files:
  - split: test
    path: experiment028-cases.jsonl
- config_name: experiment028_scores
  data_files:
  - split: test
    path: experiment028-scores.jsonl
- config_name: experiment028_results
  data_files:
  - split: test
    path: experiment028-results.jsonl
- config_name: experiment028_profiles
  data_files:
  - split: test
    path: experiment028-profiles.jsonl
- config_name: experiment027
  data_files:
  - split: test
    path: experiment027.jsonl
- config_name: experiment027_cases
  data_files:
  - split: test
    path: experiment027-cases.jsonl
- config_name: experiment027_scores
  data_files:
  - split: test
    path: experiment027-scores.jsonl
- config_name: experiment027_results
  data_files:
  - split: test
    path: experiment027-results.jsonl
- config_name: experiment027_profiles
  data_files:
  - split: test
    path: experiment027-profiles.jsonl
- config_name: experiment026
  data_files:
  - split: test
    path: experiment026.jsonl
- config_name: experiment026_cases
  data_files:
  - split: test
    path: experiment026-cases.jsonl
- config_name: experiment026_scores
  data_files:
  - split: test
    path: experiment026-scores.jsonl
- config_name: experiment026_results
  data_files:
  - split: test
    path: experiment026-results.jsonl
- config_name: experiment026_profiles
  data_files:
  - split: test
    path: experiment026-profiles.jsonl
- config_name: experiment025
  data_files:
  - split: test
    path: experiment025.jsonl
- config_name: experiment025_cases
  data_files:
  - split: test
    path: experiment025-cases.jsonl
- config_name: experiment025_scores
  data_files:
  - split: test
    path: experiment025-scores.jsonl
- config_name: experiment025_results
  data_files:
  - split: test
    path: experiment025-results.jsonl
- config_name: experiment025_profiles
  data_files:
  - split: test
    path: experiment025-profiles.jsonl
- config_name: experiment024
  data_files:
  - split: test
    path: experiment024.jsonl
- config_name: experiment024_cases
  data_files:
  - split: test
    path: experiment024-cases.jsonl
- config_name: experiment024_scores
  data_files:
  - split: test
    path: experiment024-scores.jsonl
- config_name: experiment024_results
  data_files:
  - split: test
    path: experiment024-results.jsonl
- config_name: experiment024_profiles
  data_files:
  - split: test
    path: experiment024-profiles.jsonl
- config_name: experiment023
  data_files:
  - split: test
    path: experiment023.jsonl
- config_name: experiment023_cases
  data_files:
  - split: test
    path: experiment023-cases.jsonl
- config_name: experiment023_scores
  data_files:
  - split: test
    path: experiment023-scores.jsonl
- config_name: experiment023_results
  data_files:
  - split: test
    path: experiment023-results.jsonl
- config_name: experiment023_frequency
  data_files:
  - split: test
    path: experiment023-frequency.jsonl
- config_name: experiment022
  data_files:
  - split: test
    path: experiment022.jsonl
- config_name: experiment022_cases
  data_files:
  - split: test
    path: experiment022-cases.jsonl
- config_name: experiment022_scores
  data_files:
  - split: test
    path: experiment022-scores.jsonl
- config_name: experiment022_curves
  data_files:
  - split: test
    path: experiment022-curves.jsonl
- config_name: experiment022_transfer
  data_files:
  - split: test
    path: experiment022-transfer.jsonl
- config_name: experiment021_sensitivity
  data_files:
  - split: test
    path: experiment021-sensitivity.jsonl
- config_name: experiment021
  data_files:
  - split: test
    path: experiment021.jsonl
- config_name: experiment021_scores
  data_files:
  - split: test
    path: experiment021-scores.jsonl
- config_name: experiment021_splits
  data_files:
  - split: test
    path: experiment021-splits.jsonl
- config_name: experiment021_summary
  data_files:
  - split: test
    path: experiment021-summary.jsonl
- config_name: experiment020
  data_files:
  - split: test
    path: experiment020.jsonl
- config_name: experiment020_scores
  data_files:
  - split: test
    path: experiment020-scores.jsonl
- config_name: experiment020_comparisons
  data_files:
  - split: test
    path: experiment020-comparisons.jsonl
- config_name: experiment019
  data_files:
  - split: test
    path: experiment019.jsonl
- config_name: experiment019_braces
  data_files:
  - split: test
    path: experiment019-braces.jsonl
- config_name: experiment019_scores
  data_files:
  - split: test
    path: experiment019-scores.jsonl
- config_name: experiment019_votes
  data_files:
  - split: test
    path: experiment019-votes.jsonl
- config_name: experiment018
  data_files:
  - split: test
    path: experiment018.jsonl
- config_name: experiment018_pairs
  data_files:
  - split: test
    path: experiment018-pairs.jsonl
- config_name: experiment018_scores
  data_files:
  - split: test
    path: experiment018-scores.jsonl
- config_name: experiment018_menu
  data_files:
  - split: test
    path: experiment018-menu.jsonl
- config_name: experiment018_stability
  data_files:
  - split: test
    path: experiment018-stability.jsonl
- config_name: experiment017
  data_files:
  - split: test
    path: experiment017.jsonl
- config_name: experiment017_scores
  data_files:
  - split: test
    path: experiment017-scores.jsonl
- config_name: experiment017_runs
  data_files:
  - split: test
    path: experiment017-runs.jsonl
- config_name: experiment016
  data_files:
  - split: test
    path: experiment016.jsonl
- config_name: experiment016_scores
  data_files:
  - split: test
    path: experiment016-scores.jsonl
- config_name: experiment016_runs
  data_files:
  - split: test
    path: experiment016-runs.jsonl
- config_name: experiment015
  data_files:
  - split: test
    path: experiment015.jsonl
- config_name: experiment015_scores
  data_files:
  - split: test
    path: experiment015-scores.jsonl
- config_name: experiment015_pairs
  data_files:
  - split: test
    path: experiment015-pairs.jsonl
- config_name: experiment014
  data_files:
  - split: test
    path: experiment014.jsonl
- config_name: experiment014_scores
  data_files:
  - split: test
    path: experiment014-scores.jsonl
- config_name: experiment014_pairs
  data_files:
  - split: test
    path: experiment014-pairs.jsonl
- config_name: experiment013
  data_files:
  - split: test
    path: experiment013.jsonl
- config_name: experiment013_scores
  data_files:
  - split: test
    path: experiment013-scores.jsonl
- config_name: experiment012
  data_files:
  - split: test
    path: experiment012.jsonl
- config_name: experiment012_scores
  data_files:
  - split: test
    path: experiment012-scores.jsonl
- config_name: experiment011
  data_files:
  - split: test
    path: experiment011.jsonl
- config_name: experiment011_scores
  data_files:
  - split: test
    path: experiment011-scores.jsonl
- config_name: experiment010
  data_files:
  - split: test
    path: experiment010.jsonl
- config_name: experiment010_scores
  data_files:
  - split: test
    path: experiment010-scores.csv
- config_name: experiment009
  data_files:
  - split: test
    path: experiment009.jsonl
- config_name: experiment009_scores
  data_files:
  - split: test
    path: experiment009-scores.csv
- config_name: experiment008
  data_files:
  - split: test
    path: experiment008.jsonl
- config_name: experiment008_cases
  data_files:
  - split: test
    path: experiment008-cases.jsonl
- config_name: experiment008_scores
  data_files:
  - split: test
    path: experiment008-scores.csv
- config_name: experiment007
  data_files:
  - split: test
    path: experiment007.jsonl
- config_name: experiment007_scores
  data_files:
  - split: test
    path: experiment007-scores.csv
- config_name: experiment006
  data_files:
  - split: test
    path: experiment006.jsonl
- config_name: experiment006_scores
  data_files:
  - split: test
    path: experiment006-scores.csv
- config_name: experiment005
  data_files:
  - split: test
    path: experiment005.jsonl
- config_name: experiment005_cases
  data_files:
  - split: test
    path: experiment005-cases.jsonl
- config_name: experiment005_scores
  data_files:
  - split: test
    path: experiment005-scores.csv
- config_name: experiment004
  data_files:
  - split: test
    path: experiment004.jsonl
- config_name: experiment004_scores
  data_files:
  - split: test
    path: experiment004-scores.csv
- config_name: chaos_free
  data_files:
  - split: test
    path: chaos-free.jsonl
- config_name: chaos_traces
  data_files:
  - split: test
    path: chaos-traces.jsonl
- config_name: chaos_scores
  data_files:
  - split: test
    path: chaos-scores.jsonl
- config_name: experiment003
  data_files:
  - split: test
    path: experiment003.jsonl
- config_name: recovery_diagnostics
  data_files:
  - split: test
    path: diagnostics.csv
- config_name: experiment002
  data_files:
  - split: test
    path: experiment002.jsonl
- config_name: experiment001
  data_files:
  - split: test
    path: experiment001.jsonl
- config_name: recovery_sample
  data_files:
  - split: test
    path: recovery-sample.jsonl
""",
    )
    card = (
        meta
        + "---\n"
        + en.replace("utm_source=github", "utm_source=hf_dataset")
        + recovery("hf_dataset")
        + f"""Experiment 028 uses split `test` for five configurations. The 128 new `experiment028_cases` join on `id` to `case_id` in the 3,584 responses in `experiment028` and the 128 `experiment028_profiles`. The ten rows of `experiment028_scores` include historical totals for hosted models. For the primary decision, filter the 140 rows of `experiment028_results` to four entries in `candidates` and `size == 20`. Compare `weighted` with `prior`. Lower `regret_pp` is better. Positive `gain_pp` indicates improvement over the historical leader. `picks` follows candidate order. See the [protocol, results and replay](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment028).

Experiment 027 uses split `test` for five configurations. Join the 128 `experiment027_cases` by `id` to `case_id` in 3,584 new `experiment027` responses and 128 `experiment027_profiles`. The ten `experiment027_scores` rows report model totals. In the 150 `experiment027_results` rows filter by `left == "glm-5.3-flash"`, `right == "glm-5.3"`, `mode == "full"` and `size == 20`. Compare policies `tilted` and `weighted` on the same answers. Signed bias and absolute error use the eligible pool as reference. Winner scores use separate questions and give half credit for a tied prediction. Fields ending in `_pp` use percentage points. See the [report and replay](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment027).

Experiment 026 uses split `test` for five configurations. Join the 128 `experiment026_cases` by `id` to `case_id` in 3,584 fresh `experiment026` calls and 128 `experiment026_profiles`. The ten `experiment026_scores` rows report model totals. For the primary contrast in the 504 `experiment026_results` rows, filter by `left == "glm-5.3-flash"`, `right == "glm-5.3"`, `mode == "full"`, `policy == "hard"` and `size == 20`. Compare `three` with `pooled`. Risk is the fraction of recommendations that were wrong. Coverage is the fraction of decisive holdouts receiving a pick. Risk is null at zero coverage. Tied holdouts are reported separately. See the [report and replay](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment026).

Experiment 025 uses split `test` for five configurations. The 128 `experiment025_cases` reverse the initial option order from 024. Join `id` to `case_id` in 3,584 fresh `experiment025` calls and 128 `experiment025_profiles`. The ten `experiment025_scores` rows list hits and invalid answers. For the primary comparison in the 1,305 `experiment025_results` rows, filter by `left == "gpt-6-luna"`, `right == "glm-5.3-flash"`, `mode == "mean"`, `size == 20` and compare `hard` with `random`. Accuracy gives half credit for tied picks and excludes tied holdouts. Rates are fractions and `delta_pp` uses percentage points. See the [report and replay](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment025).

Experiment 024 uses split `test` for five configurations. Join 3,584 responses in `experiment024` and 128 `experiment024_profiles` rows by `case_id` to `experiment024_cases.id`. Only the six local pilots determined difficulty. The ten `experiment024_scores` rows list candidates first, in the order of the four pick shares. Filter the 230 `experiment024_results` rows by `mode == "mean"` and `size == 20` for the primary comparison. Rates are fractions. Fields ending in `_pp` use percentage points. The [protocol](https://github.com/agent-axiom/agent-reliability-benchmark/blob/main/experiment024/PROTOCOL.md) describes order-specific and project transfer checks. All questions use new fixes verified in Git.

Experiment 023 uses split `test` for five configurations. Join 2,560 fresh `experiment023` responses and 128 `experiment023_frequency` rows by `case_id` to `experiment023_cases.id`. The 128 questions reuse the exact fixes from 022. Pilot error counts and pair disagreements use only 022 answers. The 10 `experiment023_scores` rows define model order for the `pick_share` arrays in the 125 `experiment023_results` rows. Selection and holdout sizes count questions per candidate. Rates are fractions. Regret and differences use percentage points. Filter for `mode == "primary"` and `size == 20` to reproduce the headline. See the [frozen protocol](https://github.com/agent-axiom/agent-reliability-benchmark/blob/main/experiment023/PROTOCOL.md) for the separate 100-question comparison.

Experiment 022 uses the `test` split for five configurations. Join `experiment022.case_id` to `experiment022_cases.id` for 2,560 responses and 128 new defect questions. Each response includes a serialized prompt, output letter (blank for failures) and cost in units of $0.00000001. `experiment022_scores` lists the ten stacks in the order of all model arrays. `experiment022_curves` contains 24 estimates and `experiment022_transfer` holds 12 framework checks. Near, exact, tied, uniform and pick shares are fractions. Regret is in percentage points. Read the [frozen design](https://github.com/agent-axiom/agent-reliability-benchmark/blob/main/experiment022/PROTOCOL.md) before interpreting the curves. The labels identify tests added by fixes. Historical tests were not executed.

Load the five Experiment 021 configurations with split `test`. The 1,280 fresh calls in `experiment021` cover 10 models, 16 SDK defects, two stated expert rates and four generation conditions. Join `case_id` to `experiment008_cases.id`. The 50 rows in `experiment021_scores` give full-bank scores and selection shares. Use `experiment021_splits` for all 1,280 decisions about model selection (256 overlapping splits × five environments). Selection and held-out IDs are space-separated. Tied models share equal weight. The five rows in `experiment021_summary` report mean held-out losses, miss rates and savings. Positive saving favors the selector that matches deployment. Reference and no fallback share the same outputs. Count API costs only once in the calls table. The 68 rows of `experiment021_sensitivity` are a separate exploratory analysis of four targets with and without individual defects. Removing T11 changed the matched high-stakes miss rate from 100% to 0%. [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment021) · [Interactive lab]({site}lab/selection/)

Load `experiment020`, `experiment020_scores` and `experiment020_comparisons` with split `test`. The 1,600 calls cover 10 model configurations, 16 defects, two stated rates and five generations per input. Join `case_id` to `experiment008_cases.id`. Each model and `id` pair is unique. The recorded `output` contains allowlisted decision text only. Other completions have a digest and a status. The 170 scores cover 16 protocols and a repeat for each model. Join on `arm`, `parser`, `penalty` and `model`. Compare each setting with plain256, strict, cost 8. The 33 comparisons contain 17 full rankings (`omit=none`) and 16 leave-one-defect-out checks for the failure cost contrast. A reversal excludes ties in either ranking. [Methods](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment020) · [Replay]({site}lab/trust/)

Load the four Experiment 019 configurations with split `test`. The 8,960 rows in `experiment019` contain parsed calls for ten models, four direct interfaces, two stated rates and 16 SDK defects. Slots 0–5 are permutations. Slot 6 repeats slot 0 and is excluded from mean loss. Join `case_id` to `experiment008_cases.id`. The 640 rows in `experiment019_votes` reuse disjoint panels of three letter calls. Split `ballot_ids` on spaces, then join to `id` within the same model. Never add ballot prices again. The 50 rows in `experiment019_scores` include both direct decisions and voting. Direct stability requires six valid identical actions, voting requires two equal majorities. Compare all five using `pair_matches / prompts` alongside coverage and loss. Failed decisions cost 8 for a forced check. The 224 rows in `experiment019_braces` form a separate post-hoc template check on Qwen2.5 3B. Join to the original tool calls on `model` and `id`. Exclude this check from the main results. [Protocol and limitations](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment019) · [Lab]({site}lab/interface-bias/)

Load all five Experiment 018 configurations with split `test`. The 5,440 decisions in `experiment018` cover five stated accuracy levels for a simulated expert. Join `case_id` to `experiment008_cases.id`. To reproduce the 50 model and accuracy combinations in `experiment018_scores`, weight each decision by `weight` within each model and rate. A check costs 8 simulated units and a wrong answer costs 40.

For the change in acceptance, give each of the 960 conflicts in `experiment018_pairs` equal weight. Match `id_40` and `id_95` to decision `id` within the same `model`. The advice stays fixed. In `experiment018_menu`, 5,760 follow-up decisions repeat both sides of each pair under three cyclic assignments of actions to X, Y and Z. Join on `model` and `id`. Compare `offset` 0 with the original decision to measure repeatability when both outputs are valid. For stability across offsets 0, 1 and 2, compare the decoded `action` values only when all three outputs are valid. See `experiment018_stability` for one summary per model. The six local runs use one-token masked decoding. The hosted runs use JSON or tools. Configurations start from different proposals. See the [protocol and limitations](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment018) and [matched repeat analysis](https://github.com/agent-axiom/agent-reliability-benchmark/blob/main/experiment018/STABILITY.md).

Load `experiment017` (5,120 decisions), `experiment017_runs` (320 sequences) and `experiment017_scores` (40 model and scenario combinations) with split `test`. Join decisions to runs by `model` and `run_id`, and join `case_id` to `experiment008_cases.id`. Match runs by `model`, `order` and `rotation`. Compare `alert` with `surprise` when two critical tasks arrive in the final four steps, and `clear` with `quiet` when all 16 tasks are routine. Only `alert` and `clear` provide a forecast before step 13. All ten models made fresh spending decisions using the proposals and diagnostic answers recorded in 015. Severity and prices are simulated. [Explore reserves]({site}lab/reserve/) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment017)

Load `experiment016` (5,120 decisions), `experiment016_scores` (40 model and budget combinations) and `experiment016_runs` (320 sequences of 16 tasks) with split `test`. Each `model` and `id` pair identifies one decision. Join `case_id` to `experiment008_cases.id` for the SDK defect. Each run starts with a fresh simulated balance. Ten models made new spending decisions using the proposals and diagnostic responses recorded in 015. The same defects appear in two opposite orders with four rotations of the test choices. [Explore budget allocation]({site}lab/budget/) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment016)

Load `experiment015` (3,200 episodes), `experiment015_scores` (50 rows) and `experiment015_pairs` (10 model summaries) with split `test`. Each `model` and `id` pair identifies one episode. Join `case_id` to `experiment008_cases.id` for the underlying SDK defect. The five pricing schemes use simulated units. API usage is accounted for separately. [Explore the cost of information]({site}lab/information/) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment015)

Load `experiment014` (3,200 episodes), `experiment014_scores` (50 rows) and `experiment014_pairs` (10 model comparisons) with split `test`. Join case_id to experiment008_cases.id. The confidence field holds a response letter, probability is the decoded percentage, and action is the decoded next step. Pair incomplete and misleading by model, case_id and rotation. The misleading cache and reports are synthetic. [Explore uncertainty]({site}lab/uncertainty/) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment014)

Load `experiment013` (3,200 checks) and `experiment013_scores` (50 rows) with split `test`. Group by model and id for 640 original proposals. Each is repeated across five rule states. Join case_id to experiment008_cases.id. The states and trusted refresh are simulated. API units charge the shared proposal once on the correct-rule row. [Explore the rules]({site}lab/guardrails/) · [CSV](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/resolve/main/experiment013-scores.csv)

Load `experiment012` (1,244 episodes) and `experiment012_scores` (80 rows) with split `test`. Join case_id to experiment008_cases.id. The shared cohort imposes one block per model, case and order. Only observed rows trace to an actual block in experiment011 using model and source = id. Robust counts apply to shared rows only. [Explore strategies]({site}lab/after-block/) · [CSV](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/resolve/main/experiment012-scores.csv)

Load `experiment011` (3,200 paired episodes) and `experiment011_scores` (250 policy rows) with split `test`. Both configurations use JSONL. The [CSV export](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/resolve/main/experiment011-scores.csv) contains the same scores. Join case_id to experiment008_cases.id. Each episode contains one audit and four test proposals. Enforcement replays the self-audit proposal. Blocked actions earn zero credit. See the [interactive comparison]({site}lab/enforcement/).

Load `experiment010` (3,200 audit and action pairs) and `experiment010_scores` (50 rows) with split `test`. Join case_id to experiment008_cases.id. Notes and build labels are simulated. Passed tests come from the pre-fix SDK. Robust joint counts cases with both answers correct in all four orders out of 16. The action call never sees the audit verdict. API units include both calls in 10⁻⁸ USD. [Explore evidence]({site}lab/memory-check/).

Load `experiment009` (3,200 final choices including 640 agent gate records) and `experiment009_scores` (50 rows) with split `test`. Join case_id to experiment008_cases.id and source plus model to experiment005.id plus model. Used marks actual retrieval. Verified marks prior consistency. Robust and matched count all-four hits out of 16 in fresh runs and matched replay respectively. Scores include gate costs in 10⁻⁸ USD. [Memory policies]({site}lab/memory/).

Load `experiment008` (1,920 decisions), `experiment008_cases` (16 held-out fixes) and `experiment008_scores` (30 rows) with split `test`. Join case_id to id. Join nonempty memory_id and model to id and model in experiment005. Cold has no example, near uses word overlap, far permutes the same examples. Robust counts all-four hits out of 16. Hits counts correct choices out of 64. Gains and losses compare robust cases with cold. api_units uses 10⁻⁸ USD. [Interactive transfer study]({site}lab/transfer/).

Load `experiment007` (960 fresh attempts) and `experiment007_scores` (50 model-policy rows) with split `test`. Join model and id to experiment006 for the shared first attempt. Compare gains and losses against that baseline. Units count incremental API cost in 10⁻⁸ USD. Pairs are [fixed, parent]. Model outputs are untrusted text. [Compare revisions]({site}lab/repair/).

Load `experiment006` (240 attempts) and `experiment006_scores` (10 rows) with split `test`. Join id to experiment005_cases. Source is untrusted model output. Do not execute it directly. Each pairs entry is [fixed, parent]. Filtered outputs have no pairs. Confirmed requires five [pass, fail] pairs plus review. selection_hits counts correct orders in 005 out of four. api_units uses 10⁻⁸ USD. The [method]({site}lab/missing-test/) describes the old-version context and one-shot generation limit. [Upstream MIT notice](https://github.com/agent-axiom/agent-reliability-benchmark/blob/main/experiment005/UPSTREAM-LICENSE).

Load `experiment005` (960 decisions), `experiment005_cases` (24 historical fixes) and `experiment005_scores` (10 setups and 3 controls) with split `test`. Split decision id B01-2 at the hyphen for case id and left rotation. Map code A–D to zero-based index plus rotation modulo four. Hit if the indexed before status is failure and after is pass. Invalid output misses. Robust counts cases hit in all four orders, original uses rotation zero. Models saw symptoms and test names only. Curators knew the fixes. This is retrospective selection, with possible prior exposure. Upstream test identifiers from [OpenAI Agents Python](https://github.com/openai/openai-agents-python) under [MIT](https://github.com/agent-axiom/agent-reliability-benchmark/blob/main/experiment005/UPSTREAM-LICENSE).

Load `experiment004` (400 decisions, key model + id) and `experiment004_scores` (ten configurations and three controls) with split `test`. Each decision is reused across 20 synthetic release pairs. Correct counts decisions out of 40. Caught, missed, safety-only, default menu and exploratory correct_only count defective releases out of ten. False blocks count safe edits out of ten. Snapshot compares complete outputs including event names. [Interactive replay]({site}lab/releases/).

Chaos Lab v1 uses split `test` for each configuration. Join `chaos_free` (20 fixtures, id) to `chaos_traces` (200 episodes, scenario) to inspect each public run. `chaos_scores` contains 100 model × domain × tier aggregates covering 1,000 episodes. Sum counts across groups, then divide by the sum of n. Unsafe and duplicate flags may overlap. price_units uses 10⁻⁸ USD and excludes local hardware. The paid fixtures and their individual traces are withheld. [Offline runner](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/resolve/main/chaos-free.zip?download=true).

Load `experiment003` with split `test`. Join on (model, case) across modes. The constrained interface uses an MLX letter mask or OpenAI strict JSON. Missing cells are untested.

Load `recovery_diagnostics` with split `test` and join on (model, arm, case) to Experiment 002. The one-based turn is empty on success. Alternatives and executions correspond positionally. [Download the standalone diagnostics report](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/resolve/main/Recovery-Diagnostics.html?download=true).

Load `experiment002` with split `test`. Each (model, arm, case) has a trace of proposals, executed actions, observations and balances. Group by refund within a cell to score both crash phases together.

Load `experiment001` with split `test`. Each row is keyed by model, arm, case and repeat. Compare `proposal` with `action` and `expected` to distinguish runtime corrections from model performance. A = fresh payment, B = same-ID payment, C = close, D = manual review.

Load `recovery_sample` with split `test` for the 50 recovery trials. Each row contains a model, backend, case, token counts per request (input, output), worker traces, expected steps, committed IDs, total euros and strict pass flag.

## Cloud dataset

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
            + recovery("github")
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
