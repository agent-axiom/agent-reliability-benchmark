# 025 · Can Cheap Models Tell Strong Models Apart?

[Replay a split](https://reliability.kosarevsky.dev/lab/duels/) · [Protocol frozen before inference](https://github.com/agent-axiom/agent-reliability-benchmark/blob/551a02b15ffed67258ffea2d4a632f68e464b6d4/experiment025/PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment025_results/test) · [Release files](../docs/lab/duels/)

**The local pilots made it easier to pick a winner. They also made it easier to pick the wrong one.** On GPT-6 Luna versus GLM-5.3 Flash, 20 hard questions raised the tie-adjusted score from 67.60% to 72.69% (+5.10 percentage points before rounding). Ties fell from 35.73% to 17.35%, while outright reversals rose from 14.54% to 18.64%. Once the short test named a winner, its accuracy barely moved (77.38% to 77.45%).

**The previous leader was a strong baseline.** Always picking Luna, which led this pair in 024, matched the held-out winner on 3,841 of 3,881 decisive splits (98.97%). The new full-bank gap widened from eight to 17 hits. For the pair that ended up closest in 025, GLM-5.3 Flash versus GLM-5.3 (461 vs 450 hits), hard selection scored 51.50% versus 51.91% at random. That second pair is an exploratory observation.

**Try seed 0 in the lab.** With the default hard suite, Luna wins the first order 15–13. Rotate by two and Flash wins 14–13 on the same questions. The held-out score is 124–121 for Luna. Across all splits the hard suite scores 21.59% on that rotation. Pooling all four orders reaches 96.41% at four times the calls. Select multiple orders and report ties and reversals before relying on a small suite for model selection.

## Predicting the winner

Experiment [024](../experiment024/) found a large gain when one hosted model dominated. In that run GPT-6 Luna and GLM-5.3 Flash had the closest scores among four candidates, 477 and 469 hits out of 512. We chose this pair in advance and kept it regardless of fresh results. We reused the 128 fixes and reversed each initial list of test names before rotating it. All 3,584 responses are new.

Six local models each see two orders. They rank the questions using only local answers. Four hosted models each see four orders. We use these responses for both selection and evaluation on separate questions. For each of 4,096 splits, hold out two complete four-question blocks per project. No answer option crosses the boundary. From the remaining 96 questions, take five per project and predict the winner by correct answer count. Check the prediction against 32 separate questions in all four orders. This costs 20 calls per candidate for selection alone. Repeat separately for each order and average those four runs.

**Primary score** is one point for the right winner, half for a tied pick and zero for the wrong winner. The holdout had a winner on 3,881 splits. The 215 tied holdouts have no direction and are excluded. A 50% score is what a fair coin would get in expectation. Decisive accuracy additionally omits tied picks. Signal is the share of selected presentations where exactly one model was right on splits with a held-out winner. Deltas use unrounded scores.

| Policy | Score | Δ pp | Right pick | Tied pick | Reversed | Decisive accuracy | Signal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random | 67.60% | +0.00 | 49.73% | 35.73% | 14.54% | 77.38% | 6.20% |
| hard | 72.69% | +5.10 | 64.02% | 17.35% | 18.64% | 77.45% | 15.46% |
| stable | 67.33% | -0.27 | 58.39% | 17.87% | 23.74% | 71.10% | 12.12% |
| split | 63.74% | -3.86 | 34.28% | 58.93% | 6.80% | 83.45% | 3.01% |
| easy | 53.88% | -13.71 | 9.55% | 88.66% | 1.78% | 84.26% | 0.57% |

Random samples equally from each project. Hard takes the most local mistakes out of 12. Stable takes the most local models missing both orders. Split maximizes pairwise local disagreement about correctness. Easy takes the fewest local errors. The same seed resolves ranking ties.

## What changes across pairs?

Each row compares 20 questions per candidate. Fixed left and right always choose the named side even if its short test score is lower. Choosing the better fixed policy after reading the results uses hindsight.

| Pair | Random | Hard | Δ pp | Random ties | Hard ties | Fixed left | Fixed right |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna vs glm-5.3-flash | 67.60% | 72.69% | +5.10 | 35.73% | 17.35% | 98.97% | 1.03% |
| gpt-6-luna vs gpt-6.2-sol | 78.33% | 95.63% | +17.30 | 43.34% | 8.74% | 0.00% | 100.00% |
| gpt-6-luna vs glm-5.3 | 77.20% | 85.59% | +8.39 | 26.02% | 15.64% | 99.20% | 0.80% |
| gpt-6.2-sol vs glm-5.3-flash | 87.25% | 99.06% | +11.81 | 19.74% | 1.51% | 100.00% | 0.00% |
| gpt-6.2-sol vs glm-5.3 | 92.71% | 99.91% | +7.20 | 12.90% | 0.18% | 100.00% | 0.00% |
| glm-5.3-flash vs glm-5.3 | 51.91% | 51.50% | -0.42 | 26.29% | 14.28% | 75.99% | 24.01% |

## Sensitivity for Luna versus Flash

Pooled combines four orders for selection, so it needs 80 calls per model. Both valid drops a paired presentation if either model exceeded the token limit or gave an invalid answer. The filter applies to selection and evaluation and can change the winner. The three lead rows group the primary results by the absolute hit difference on the holdout.

| Selection | Random | Hard | Δ pp | Random ties | Hard ties | Decisive splits |
| --- | --- | --- | --- | --- | --- | --- |
| Average | 67.60% | 72.69% | +5.10 | 35.73% | 17.35% | 3881 |
| Original | 71.97% | 95.74% | +23.77 | 32.93% | 5.44% | 3881 |
| Rotate 1 | 85.54% | 98.76% | +13.22 | 20.87% | 0.31% | 3881 |
| Rotate 2 | 48.03% | 21.59% | -26.44 | 47.93% | 30.10% | 3881 |
| Rotate 3 | 64.84% | 74.67% | +9.83 | 41.20% | 33.55% | 3881 |
| Pooled | 79.55% | 96.41% | +16.85 | 11.98% | 2.19% | 3881 |
| Both valid | 71.48% | 73.46% | +1.98 | 35.56% | 16.08% | 3881 |
| Lead of 1 | 68.18% | 72.23% | +4.05 | 29.87% | 18.18% | 447 |
| Lead of 2–4 | 69.75% | 75.69% | +5.94 | 33.31% | 16.51% | 1688 |
| Lead of 5+ | 65.36% | 69.91% | +4.55 | 39.58% | 17.94% | 1746 |

| Questions | Random | Hard | Stable | Split | Easy |
| --- | --- | --- | --- | --- | --- |
| 8 | 59.59% | 68.56% | 69.63% | 57.99% | 50.18% |
| 16 | 65.19% | 68.98% | 64.17% | 62.89% | 51.92% |
| 20 | 67.60% | 72.69% | 67.33% | 63.74% | 53.88% |
| 32 | 73.26% | 80.83% | 74.49% | 61.17% | 60.24% |
| 48 | 78.10% | 80.20% | 81.25% | 66.09% | 68.24% |
| 64 | 81.57% | 80.40% | 81.65% | 85.38% | 74.30% |
| 96 | 86.14% | 86.14% | 86.14% | 86.14% | 86.14% |

At 96 all policies use the same questions. The 4,096 splits reuse a single bank. They are correlated and are not independent replications. Repeated presentations share one correct label. One response per menu mixes presentation effects and sampling noise.

## What the models did

Each symptom comes from a real fix in OpenAI Agents Python, Pydantic AI, LangGraph or Agno. The model chooses which of four test names was introduced in the patch. Git verifies membership. We did not execute historical tests or measure ability to repair code. Local inference chooses among four letter tokens. The hosted stacks use free text with a 384-token cap. Format errors and length stops count as misses in the primary test. Always correct counts defects answered correctly in every tested order.

| Model | Role | Hits | Calls | Always correct | Invalid | API USD |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | candidate | 478 | 512 | 117 | 13 | 0.0236779 |
| gpt-6.2-sol | candidate | 499 | 512 | 123 | 0 | 0.1580480 |
| glm-5.3-flash | candidate | 461 | 512 | 107 | 0 | 0.0123433 |
| glm-5.3 | candidate | 450 | 512 | 94 | 12 | 0.1360764 |
| Qwen2.5-3B-Instruct-4bit | pilot | 137 | 256 | 41 | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | pilot | 184 | 256 | 72 | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | pilot | 71 | 256 | 4 | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | pilot | 140 | 256 | 38 | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | pilot | 112 | 256 | 30 | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | pilot | 87 | 256 | 13 | 0 | 0.0000000 |

The 2,048 completed hosted responses cost an estimated **$0.3301456** at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list rates. One additional Luna attempt had unconfirmed usage and was retried. Including its full $0.0008672 reservation puts the ledger at **$0.3310128 of $5**. Provider invoices may differ. The 25 invalid completions include 15 length stops and ten other non-answers. The 1,536 local calls have no API charge. Hardware, time and electricity are excluded.

## Reproduction

From the repository root with Python 3.12, use the standard library for offline checks. Replay recomputes all derived files from the released calls, checking prompt, revision, usage, candidate identity and labels. CI checks a clean diff. Model outputs are normalized to a single letter or an empty string with status.

```sh
python3 -m unittest discover -s experiment025
python3 experiment025/replay.py
git diff --exit-code -- docs/lab/duels
```

For source checks, use `python3 experiment024/verify.py SOURCE_DIR` with the [pinned Git histories](../experiment022/README.md#reproduce-without-model-access). The [024 protocol](../experiment024/PROTOCOL.md) specifies the split hashes and local rankings. The browser can recompute a split by seed, including selected cases and model scores.

All five configurations use split `test`. Join the bank's `id` to `case_id`. Use `model` for stacks. The release stores rates as fractions, differences as percentage points and money as units of USD 0.00000001. Only sum costs in the calls file once.

| Configuration | Rows | Contents |
|---|---:|---|
| `experiment025_cases` | 128 | Same IDs as 024, new starting order, PR and Git evidence |
| `experiment025` | 3,584 | Prompt, output, normalized prediction, correctness, status and usage |
| `experiment025_profiles` | 128 | Local statistics, eligibility and selection counts at size 20 |
| `experiment025_scores` | 10 | Roles, accuracy counts by order and cost |
| `experiment025_results` | 1,305 | 1,260 main rows, 30 validity checks and 15 margin rows |

Filter for `left == "gpt-6-luna"`, `right == "glm-5.3-flash"`, `size == 20`, `mode == "mean"`. Compare `hard` with `random`. Modes `r0` to `r3` select on one order. Modes `valid`, `margin1`, `margin2_4` and `margin5` use the mean of separate order runs. Trial counts in those modes and `mean` include four runs per split. Divide by four for split counts. A null rate means the denominator was zero. The `usable` field is the mean number of paired selection presentations per decisive trial.

### Optional new inference

Use a separate checkout and the [022 setup](../experiment022/README.md#fresh-collection). Check rates first. Keep one private OUTPUT directory outside the checkout across all hosted retries. Starting a new directory creates a new budget. A fresh run overwrites the result files locally.

```sh
# Once per local checkpoint
python experiment025/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# All four hosted models
python experiment025/hosted.py OUTPUT ENV_FILE
python experiment025/replay.py OUTPUT
python experiment025/audit.py OUTPUT/duels.sqlite
```
