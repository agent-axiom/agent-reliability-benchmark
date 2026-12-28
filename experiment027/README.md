# 027 · Can We Correct Benchmark Selection Bias?

[Interactive lab](https://reliability.kosarevsky.dev/lab/bias/) · [Protocol frozen before inference](https://github.com/agent-axiom/agent-reliability-benchmark/blob/e005cc935e035a19b53f708af5d2cd310f018727/experiment027/PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment027_results/test) · [Release files](../docs/lab/bias/)

**Yes, for the gap on this bank.** On the same 20 questions, weighting reduced mean signed bias from **+1.250 to −0.067 percentage points** for GLM-5.3 Flash versus GLM-5.3. Mean absolute error fell from **3.645 to 2.921 points**. The corrected estimate was closer on 2,515 splits, farther on 1,413 and unchanged on 168.

**Predicting a winner is a different decision.** The held-out winner score fell from **59.33% to 57.73%**. Across all six pairs, weighting reduced mean absolute error in every comparison but improved the winner score in only two. Use the weighted estimate to describe this pool. Check model selection separately against the tasks you want to predict.

## The same answers with two scoring methods

In [026](../experiment026/) GLM-5.3 performed better on hard questions while GLM-5.3 Flash led on the held-out questions on average. For 027 we fixed that same pair in advance. We ask how well a short test estimates the gap between them and how well it predicts the winner on other questions. All gaps are **Flash minus GLM-5.3** for this pair. In other pairs the left model comes first.

For each of 4,096 seeded splits, hold out two complete groups of four related questions per project. Each of the four projects has 24 eligible questions and eight held out. No option crosses the boundary. Six local pilots each see two answer orders. Within each eligible pool, rank questions by total pilot mistakes out of 12 and form three tiers of eight questions. These are relative ranks. Identical error counts can straddle a tier boundary. A seeded shuffle resolves ties. A separate seeded draw samples within each tier.

Take five questions per project. Each hosted candidate sees all four orders of each selected question, for 80 calls per candidate. The main comparison uses exactly the same responses twice.

- **Tilted** samples three hard questions, one middle and one easy per project. Raw scoring gives the tiers 60%, 20% and 20% of the score.
- **Weighted** gives the three tiers equal weight. The inclusion probabilities under uniform within-tier sampling are 3/8, 1/8 and 1/8. Multiplying each answer by the reciprocal of its inclusion probability gives relative weights of 1, 3 and 3. This accounts for the lower sampling rate of middle and easy questions.

The **hard** control takes the highest-ranked questions, and **random** samples uniformly within each project. **Balanced** takes two hard, two middle and one easy question per project, then gives the tiers equal total weight. For every size, see the [quota table](PROTOCOL.md). At size 16 weighted and balanced coincide by construction.

## Estimating the gap

The target is the gap in percentage points on all 96 eligible questions, including the short test. Its average across splits was **+2.348 pp**. A positive bias overstates the left model's advantage. The prespecified criterion was a smaller magnitude of mean signed bias for Weighted than Tilted. Under uniform sampling without replacement and complete responses, equal weighting of these equally sized strata is unbiased in expectation by construction. The empirical question is how much error remains on individual samples.

| Plan | Gap | Bias | MAE | RMSE | Closer | Farther |
| --- | --- | --- | --- | --- | --- | --- |
| hard | +5.299 | +2.951 | 3.562 | 4.318 | 1856 | 1841 |
| random | +2.412 | +0.064 | 3.091 | 3.879 | 2086 | 1623 |
| tilted | +3.598 | +1.250 | 3.645 | 4.534 | 0 | 0 |
| weighted | +2.281 | -0.067 | 2.921 | 3.764 | 2515 | 1413 |
| balanced | +2.332 | -0.016 | 2.940 | 3.670 | 2352 | 1637 |

MAE averages absolute gap errors. RMSE is the square root of the average squared error and gives larger misses more weight. Gap, bias, MAE and RMSE are in percentage points. Closer and farther count splits where absolute error fell or rose relative to Tilted. The rest were unchanged.

A deterministic hardest-only suite omits entire tiers. No reweighting can infer the unobserved tiers' scores from those responses alone. The weighted design needs some examples from every tier.

## Predicting the winner

The 32 held-out questions are scored in all four orders. They never enter the short test, the calculation of its weights or the pool reference. The winner score gives one point for the correct sign, half for a tied prediction and zero for a reversal. We score direction on 3750 splits with a held-out winner and exclude 346 held-out ties. Coverage is the share of decisive splits with a pick. Risk is the fraction of picks that were wrong. Holdout MAE compares the short-test gap with the gap on the 32 separate questions over all splits, including ties.

| Plan | Right | Wrong | Tied pick | Coverage | Risk | Winner score | Holdout MAE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hard | 2468 | 1100 | 182 | 95.15% | 30.83% | 68.24% | 5.523 |
| random | 1958 | 1384 | 408 | 89.12% | 41.41% | 57.65% | 4.595 |
| tilted | 2081 | 1381 | 288 | 92.32% | 39.89% | 59.33% | 5.302 |
| weighted | 2060 | 1480 | 210 | 94.40% | 41.81% | 57.73% | 4.518 |
| balanced | 1995 | 1461 | 294 | 92.16% | 42.27% | 57.12% | 4.492 |

### When a correction changes the decision

In an exploratory paired check, weighting turned 103 wrong picks into correct ones and 152 correct picks into wrong ones. Another 57 correct and 43 wrong picks became ties. Of the original ties, 85 became correct and 93 became wrong. To inspect both directions, choose Weighted with the default pair and 20 questions in the [lab](https://reliability.kosarevsky.dev/lab/bias/).

| Seed | Raw gap | Weighted gap | Held-out gap | Effect |
| --- | ---: | ---: | ---: | --- |
| 4 | +3.75 | −3.47 | +7.81 | Lost a correct pick |
| 6 | −1.25 | +2.08 | +1.56 | Fixed a wrong pick |

Flash won 2,910 of 3,750 decisive holdouts. Always picking Flash would score **77.60%**, above even the hardest-only strategy. This is a retrospective reference using the observed winner frequency. A preference for Flash can increase the winner score while exaggerating the gap. The overlapping splits repeatedly sample the same finite bank, so this frequency does not establish a prior for another bank.

## Six pairs and four sizes

Only the GLM pair with 20 questions was primary. Raw refers to Tilted. Bias and MAE use the eligible pool, in percentage points. Winner scores use separate questions.

| Pair | Raw bias | Weighted bias | Raw MAE | Weighted MAE | Raw winner | Weighted winner |
| --- | --- | --- | --- | --- | --- | --- |
| glm-5.3-flash vs glm-5.3 | +1.250 | -0.067 | 3.645 | 2.921 | 59.33% | 57.73% |
| gpt-6-luna vs gpt-6.2-sol | -1.940 | +0.016 | 3.011 | 2.146 | 91.04% | 86.85% |
| gpt-6-luna vs glm-5.3-flash | +0.409 | -0.001 | 3.125 | 2.482 | 68.13% | 70.86% |
| gpt-6-luna vs glm-5.3 | +1.659 | -0.068 | 3.307 | 2.520 | 92.27% | 91.93% |
| gpt-6.2-sol vs glm-5.3-flash | +2.349 | -0.017 | 4.732 | 3.452 | 90.33% | 90.64% |
| gpt-6.2-sol vs glm-5.3 | +3.599 | -0.084 | 4.588 | 2.965 | 99.73% | 98.96% |

The following rows keep the primary pair and vary sample size. In the last row we drop a paired presentation when either model gave an invalid response. We renormalize using the remaining presentation weights in selection, pool and holdout. This can change the winner and the denominator. It can also hide real failures to follow the output format.

| Size | Raw bias | Weighted bias | Raw MAE | Weighted MAE | Raw winner | Weighted winner |
| --- | --- | --- | --- | --- | --- | --- |
| 16 | +0.790 | -0.044 | 3.966 | 3.320 | 57.31% | 56.05% |
| 20 | +1.250 | -0.067 | 3.645 | 2.921 | 59.33% | 57.73% |
| 32 | +1.409 | -0.029 | 2.602 | 2.048 | 65.05% | 60.81% |
| 48 | +1.235 | +0.013 | 1.718 | 1.386 | 71.21% | 65.31% |
| 20, both valid | +1.055 | -0.079 | 3.564 | 2.770 | 42.32% | 42.13% |

## Data and limits

We reused the 128 fixes from 024, 32 each from OpenAI Agents Python, Pydantic AI, LangGraph and Agno. We swapped the last two options in the initial 024 menu before rotation. No prompt repeats a previous order for the same case from 024, 025 or 026. Each question asks which of four test names was introduced in the fix described by a symptom. Git history establishes the label. We did not execute historical tests or measure the ability to repair code.

All 3,584 responses are fresh. Local MLX models choose among four letter tokens. Hosted models use free text with a 384-token cap. Length stops and non-answers count as misses in the main analysis. Always correct counts questions answered correctly under every tested order.

| Model | Role | Hits | Calls | Always correct | Invalid | API USD |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | candidate | 478 | 512 | 114 | 13 | 0.0239034 |
| gpt-6.2-sol | candidate | 496 | 512 | 123 | 0 | 0.1580480 |
| glm-5.3-flash | candidate | 464 | 512 | 110 | 0 | 0.0125603 |
| glm-5.3 | candidate | 452 | 512 | 98 | 13 | 0.1316192 |
| Qwen2.5-3B-Instruct-4bit | pilot | 154 | 256 | 48 | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | pilot | 195 | 256 | 81 | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | pilot | 72 | 256 | 6 | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | pilot | 136 | 256 | 39 | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | pilot | 114 | 256 | 24 | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | pilot | 89 | 256 | 16 | 0 | 0.0000000 |

The 2,048 completed hosted requests cost an estimated **$0.3261309** at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list rates. Two additional Sol requests returned HTTP 504 without usage. The shared ledger retained $0.034512 for those attempts, bringing the total including reserves to **$0.3606429 of $5**. This estimate excludes local compute and may differ from the invoice.

Thirteen GLM-5.3 responses were invalid. Restricting the two models to paired valid answers changes the full-bank Flash lead from 12 hits in 512 presentations to 4 in 499. On this subset both winner scores fall below 43%. The direction of the MAE improvement survives the change in scoring.

The full response matrix enables comparisons at equal test sizes without further inference. Collecting it required all 2,048 completed hosted calls. The 4,096 splits overlap and the rotations reuse a single label. This is a descriptive result on one fixed bank. Correction addresses the known sampling design. It does not address which defects entered this bank in the first place or whether they resemble production traffic.

## Reproduce offline

From the repository root with Python 3.12, offline replay uses the standard library. It checks prompt, revision, usage, prediction and score for each response. It rebuilds all released tables. CI checks a clean diff. The diagnostic prints the paired winner transitions and the first seed for each observed outcome.

```sh
python3 -m unittest discover -s experiment027
python3 experiment027/replay.py
python3 experiment027/diagnostic.py
git diff --exit-code -- docs/lab/bias
```

Run `python3 experiment024/verify.py SOURCE_DIR` with the [pinned Git histories](../experiment022/README.md#reproduce-without-model-access) to check the source patches. The [024 protocol](../experiment024/PROTOCOL.md) defines the block splits and tie order. The [027 protocol](PROTOCOL.md) defines the draw and estimators.

All Hugging Face configurations use split `test`. Join `id` in the case bank to `case_id`. Monetary units are USD 0.00000001. Sum `api_units` in the calls file alone for the completed-response estimate. Only normalized answer letters or empty strings are stored.

| Configuration | Rows | Contents |
|---|---:|---|
| `experiment027_cases` | 128 | Case IDs, new starting menu, PR and Git provenance |
| `experiment027` | 3,584 | Prompt, output, prediction, correctness, status, tokens and cost |
| `experiment027_profiles` | 128 | Pilot statistics, eligibility and selection counts at size 20 |
| `experiment027_scores` | 10 | Model roles, hits by order, invalids and cost |
| `experiment027_results` | 150 | Six pairs × five sampling plans × five settings |

For the primary contrast filter by `left == "glm-5.3-flash"`, `right == "glm-5.3"`, `mode == "full"`, `size == 20`. Compare `policy == "tilted"` with `policy == "weighted"`. The four full sizes and one additional `valid` setting at size 20 give five settings. Fields ending in `_pp` are in percentage points. Rates are fractions. Null means the denominator is zero.

### Optional fresh inference

Use a separate checkout and the [022 setup](../experiment022/README.md#fresh-collection). Check rates first. Keep one private OUTPUT directory outside the checkout across retries. A new directory starts a separate budget. Replay with an OUTPUT argument overwrites results in the local checkout.

```sh
# Once per local checkpoint
python experiment027/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# All four hosted models
python experiment027/hosted.py OUTPUT ENV_FILE
python experiment027/replay.py OUTPUT
python experiment027/audit.py OUTPUT/bias.sqlite
```
