# 026 · Can a Benchmark Know When to Abstain?

[Interactive lab](https://reliability.kosarevsky.dev/lab/abstain/) · [Protocol frozen before inference](https://github.com/agent-axiom/agent-reliability-benchmark/blob/856750dd1549c3781f4d76de868c56ad9a369752/experiment026/PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment026_results/test) · [Release files](../docs/lab/abstain/)

**The three-order rule missed its target.** On GLM-5.3 Flash vs GLM-5.3, the pooled winner was wrong on 69.31% of recommendations. Requiring that winner to lead in at least three orders lowered coverage from 99.38% to **82.21%** and raised risk to **71.25%**. It withheld 383 wrong picks and 255 right ones. Requiring all four orders raised risk again to 81.76% at only 16.53% coverage.

The stricter rule made fewer wrong calls in total (2,176 vs 2,559). That helps when deferral is cheap. Yet its remaining recommendations were less reliable than the pooled baseline. At the illustrative costs below, both rules lost more than always deferring.

## When should a short test name a winner?

In [025](../experiment025/), harder questions reduced ties but increased wrong picks on our primary pair. For 026 we chose the pair with the smallest overall gap in 025, GLM-5.3 Flash and GLM-5.3 (461 vs 450 of 512). This choice was fixed before the new responses arrived. We asked whether agreement across answer orders could tell us when to defer a recommendation.

We score on 3715 splits with a held-out winner. The other 381 held-out ties have no direction. We count picks on those separately. **Coverage** is the share of decisive splits where the rule makes a recommendation. **Risk** is the share of those recommendations that are wrong. A dash means there were no observations for that denominator. A rule that never makes a recommendation has undefined risk.

The primary rule requires the pooled winner to win at least three orders strictly. The prespecified target requires lower risk than pooling alone, at most 5% risk and at least 50% coverage. The thresholds are illustrative. They do not establish a safe deployment policy.

| Rule | Calls per model | Right | Wrong | Deferred | Coverage | Risk | Picks on ties | Loss per 100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pooled | 80 | 1133 | 2559 | 23 | 99.38% | 69.31% | 379 | 69.01 |
| 3 of 4 | 80 | 878 | 2176 | 661 | 82.21% | 71.25% | 320 | 62.13 |
| 4 of 4 | 80 | 112 | 502 | 3101 | 16.53% | 81.76% | 55 | 30.21 |
| Lead ≥ 4 | 80 | 929 | 2476 | 310 | 91.66% | 72.72% | 364 | 68.32 |
| Lead ≥ 8 | 80 | 316 | 1659 | 1740 | 53.16% | 84.00% | 176 | 54.02 |
| First order | 20 | 872 | 1839 | 1004 | 72.97% | 67.83% | 283 | 54.91 |
| 025 leader | 0 | 2549 | 1166 | 0 | 100.00% | 31.39% | 381 | 31.39 |

- **Pooled** adds hits over four orders and defers on an exact tie.
- **3 of 4** and **4 of 4** require the pooled winner to win at least three or all four orders outright. A tied order gives no vote.
- **Lead ≥ 4** and **Lead ≥ 8** require that many more hits across the four orders combined.
- **First order** uses the initial presentation alone and defers on a tie.
- **025 leader** always picks the higher-scoring model from the previous experiment. That ranking used these same defects, including the held-out cases. It measures persistence on this bank.

If we discarded pooled recommendations at random to match the coverage of a stricter rule, expected risk among the remaining picks would still equal pooled risk, provided at least one pick remains. The risk difference measures how well the rule targets errors beyond this effect. The loss column charges one unit per wrong choice and 0.2 per deferral, with zero for correct picks. Always deferring costs 20 units per 100 decisive splits. These units are separate from inference costs. Adjust the cost in the lab.

## Why the agreement rule failed here

This exploratory breakdown was added after collection. Over the 4,096 splits, GLM-5.3 averaged 79.51% correct on the 20 hard questions across all orders. Flash averaged 70.08%. On the held-out questions Flash led 91.43% to 90.25%. Agreement across rotations of a hard question cannot tell us how representative the question is.

| 3 of 4 recommends | Flash wins holdout | GLM-5.3 wins holdout | Holdout tied |
|---|---:|---:|---:|
| Flash | 0 | 2 | 0 |
| GLM-5.3 | 2,174 | 878 | 320 |
| Defer | 375 | 286 | 61 |

On decisive holdouts the rule picked GLM-5.3 **3,052 times out of 3,054 recommendations**. Flash actually won 2,549 of 3,715 decisive holdouts. This shows how a stable preference for one candidate can carry across answer orders while reversing on other questions.

**Replay in the lab.** Keep the default settings. On seed 0, GLM-5.3 wins three orders and ties one. Flash wins the holdout 123–120. At seed 8 deferring avoids an error. At seed 31 the same rule withholds a correct pick. These examples illustrate the aggregate counts.

**Scoring matters too.** Flash won 468–462 over all 512 presentations. GLM-5.3 produced seven non-answers and two length stops. Dropping those nine paired presentations flips the lead to GLM-5.3, 462–459 out of 503. Under this diagnostic the risk of pooling falls to 42.45%, yet the three-order filter still raises it to 44.92%.

## All six pairs

Each row compares 20 hard questions under four orders. A negative difference means lower risk among the remaining recommendations. Only the first pair is the primary comparison. Each pair has its own set of decisive holdouts.

| Pair | Pooled coverage | Pooled risk | 3 of 4 coverage | 3 of 4 risk | Δ risk pp | Target |
| --- | --- | --- | --- | --- | --- | --- |
| glm-5.3-flash vs glm-5.3 | 99.38% | 69.31% | 82.21% | 71.25% | +1.94 | No |
| gpt-6-luna vs gpt-6.2-sol | 100.00% | 0.00% | 94.53% | 0.00% | +0.00 | No |
| gpt-6-luna vs glm-5.3-flash | 99.62% | 12.72% | 93.76% | 13.49% | +0.77 | No |
| gpt-6-luna vs glm-5.3 | 89.14% | 51.62% | 27.90% | 69.46% | +17.84 | No |
| gpt-6.2-sol vs glm-5.3-flash | 100.00% | 0.00% | 99.56% | 0.00% | +0.00 | No |
| gpt-6.2-sol vs glm-5.3 | 97.81% | 0.38% | 86.78% | 0.00% | -0.38 | Yes |

## Changes in size, selection and validity

The primary pair is fixed here. Hard ranks eligible questions by total errors from six local pilots in two orders each. Random uses the same seeded order that resolves ranking ties. The last two rows discard both responses in a paired presentation if either is invalid, for selection and evaluation. This can change the reference winner and the eligible denominator. It can also hide real format failures.

| Suite | Pooled coverage | Pooled risk | 3 of 4 coverage | 3 of 4 risk | Δ risk pp | Target |
| --- | --- | --- | --- | --- | --- | --- |
| 8 hard | 99.11% | 69.04% | 51.01% | 71.03% | +1.99 | No |
| 8 random | 76.10% | 51.04% | 18.47% | 57.87% | +6.83 | No |
| 16 hard | 99.38% | 68.99% | 81.86% | 72.31% | +3.32 | No |
| 16 random | 86.78% | 52.85% | 29.74% | 57.01% | +4.16 | No |
| 20 hard | 99.38% | 69.31% | 82.21% | 71.25% | +1.94 | No |
| 20 random | 86.51% | 52.36% | 33.92% | 56.75% | +4.38 | No |
| 32 hard | 96.26% | 77.29% | 68.94% | 81.65% | +4.35 | No |
| 32 random | 90.01% | 53.05% | 38.01% | 58.64% | +5.59 | No |
| 48 hard | 92.25% | 88.15% | 35.88% | 89.95% | +1.79 | No |
| 48 random | 91.44% | 53.05% | 40.43% | 58.85% | +5.81 | No |
| 20 hard, both valid | 99.86% | 42.45% | 82.57% | 44.92% | +2.47 | No |
| 20 random, both valid | 86.15% | 57.43% | 31.76% | 64.60% | +7.17 | No |

## What the models saw

The bank contains the same 128 real fixes as 024 and 025, 32 each from OpenAI Agents Python, Pydantic AI, LangGraph and Agno. Given a symptom, choose which of four real test names was added in that patch. Git history supplies the label. We did not run historical tests or ask the models to fix code. We swapped options B and C in the initial 024 order, then rotated left to create four orders. No case repeats a prompt from 024 or 025. All ten models ran again. Local MLX pilots choose among four single tokens. Hosted models generate text with a 384-token limit. Non-answers and length stops count as wrong unless explicitly filtered. Always correct counts questions answered correctly under every tested order.

| Model | Role | Hits | Calls | Always correct | Invalid | API USD |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | candidate | 480 | 512 | 116 | 9 | 0.0233239 |
| gpt-6.2-sol | candidate | 497 | 512 | 123 | 0 | 0.1580480 |
| glm-5.3-flash | candidate | 468 | 512 | 111 | 0 | 0.0126138 |
| glm-5.3 | candidate | 462 | 512 | 103 | 9 | 0.1352448 |
| Qwen2.5-3B-Instruct-4bit | pilot | 149 | 256 | 48 | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | pilot | 191 | 256 | 79 | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | pilot | 72 | 256 | 3 | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | pilot | 145 | 256 | 44 | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | pilot | 110 | 256 | 21 | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | pilot | 96 | 256 | 18 | 0 | 0.0000000 |

At [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list rates, usage on 2,048 completed hosted calls totals **$0.3292305**. One additional Luna attempt had unconfirmed usage and was retried. Including the full $0.0008647 reservation gives **$0.3300952 of $5** in the budget ledger. The invoice can differ. The 18 invalid answers include 11 length stops and seven other non-answers. The 1,536 local calls have no API fee. Energy, hardware and setup time are excluded.

For each of 4,096 seeded splits, hold out two full groups of four related questions per project. The remaining 96 questions are eligible for selection. No option crosses that boundary. Select an equal number per project. The ranking uses only local pilot results. Decision rules see only selected scores or the previous ranking. The reference compares hosted total hits across all four orders on the other 32 questions. The complete matrix permits replay of all rules without extra calls. The lab shows every order for inspection even if the selected rule uses fewer.

The splits overlap, the rotations share labels and only one completion was sampled per order. These are descriptive results on one bank. The order effect cannot be separated from generation noise. A low observed error rate on very few picks is weak evidence for a decision rule.

## Reproduce offline

From the repository root with Python 3.12, replay uses the standard library. It checks the published prompt, prediction, revision, usage and score for each response, then rebuilds the five files. CI checks a clean diff. The lab can replay individual seeds in the browser.

```sh
python3 -m unittest discover -s experiment026
python3 experiment026/replay.py
python3 experiment026/diagnostic.py
git diff --exit-code -- docs/lab/abstain
```

For source checks, run `python3 experiment024/verify.py SOURCE_DIR` with the [pinned Git histories](../experiment022/README.md#reproduce-without-model-access). The [024 protocol](../experiment024/PROTOCOL.md) specifies the seeded block splits. The [026 protocol](PROTOCOL.md) fixes the menu transformation and rules.

All Hugging Face configurations use split `test`. Join the bank's `id` to `case_id`. Monetary units are USD 0.00000001. Sum `api_units` in the calls file only once for the completed-response estimate. Only normalized output letters or empty strings are stored.

| Configuration | Rows | Contents |
|---|---:|---|
| `experiment026_cases` | 128 | Same case IDs, new starting menu, PR and Git provenance |
| `experiment026` | 3,584 | Prompt, output, prediction, correctness, status, tokens and cost |
| `experiment026_profiles` | 128 | Local statistics and selection counts at size 20 |
| `experiment026_scores` | 10 | Model roles, hits by order, invalids and cost |
| `experiment026_results` | 504 | Six pairs × two sampling policies × seven rules × six settings |

For the primary contrast filter by `left == "glm-5.3-flash"`, `right == "glm-5.3"`, `policy == "hard"`, `size == 20`, `mode == "full"`. Compare `three` with `pooled`. Five suite sizes use full scoring. The additional setting uses `mode == "valid"` and size 20. Rates are fractions. The `risk_delta_pp` field subtracts pooled risk in percentage points. The `wrong_rate` field uses all decisive splits as denominator. The `loss` field stores loss per decisive split. The two withheld counts describe pooled picks that the named rule declined to make. The `target` flag applies the same three criteria to every row for inspection.

### Optional fresh inference

Use a separate checkout and follow the [022 setup](../experiment022/README.md#fresh-collection). Check rates first. Keep one private OUTPUT directory outside the checkout across retries. A new directory starts a separate budget. Replay with an OUTPUT argument replaces published results in the local checkout.

```sh
# Once per local checkpoint
python experiment026/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# All four hosted models
python experiment026/hosted.py OUTPUT ENV_FILE
python experiment026/replay.py OUTPUT
python experiment026/audit.py OUTPUT/abstain.sqlite
```
