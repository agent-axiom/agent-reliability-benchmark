# 024 · Can Cheap Models Build Benchmarks for Expensive Models?

[Interactive lab](https://reliability.kosarevsky.dev/lab/curation/) · [Protocol fixed before inference](https://github.com/agent-axiom/agent-reliability-benchmark/blob/09529dce71d53d04fe07895c9f1ca2b80e99c152/experiment024/PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment024_results/test) · [Release files](../docs/lab/curation/)

**Local models helped select tests when there was a clear winner.** Using the 20 questions that local models missed most often raised the chance of picking a near-best hosted model from **73.26% to 96.63%** (+23.36 percentage points before rounding). Ties for first fell from 51.54% to 7.47%. The advantage held in all four answer orders. Selecting on disagreement alone scored 60.21%.

**One candidate accounts for much of the gain.** The hard suite picked GPT-6.2 Sol 95.99% of the time. Always picking it achieved 100% near success on this bank. In an exploratory replay excluding Sol, the advantage shrank to **+1.78 points**. The evidence supports finding informative questions in an existing bank. It leaves open how well this works for close competitors or for generating new questions and labels.

## A new bank and separate roles

We selected 32 more fixes each from OpenAI Agents Python, Pydantic AI, LangGraph and Agno. Each of the 128 new questions describes a symptom in English and asks which of four real test names was added in the same patch. We hand-wrote the descriptions from upstream changes, grouped related fixes into quartets and balanced answer positions within each quartet. None of the PRs or target test names appeared in the previous defect banks. The repositories and collection histories are shared with [022](../experiment022/README.md#reproduce-without-model-access). This is a curated sample of fixes with named tests. The label is patch membership checked in Git. We did not run historical tests or ask agents to repair the code.

Six local MLX models rank questions. Four hosted models compete. Every local model sees the initial menu and one left rotation. Every hosted model sees all four left rotations. A model gets a fresh context with the symptom, project and test names. Local decoding chooses the highest scoring letter among four single tokens, while hosted responses use free text and a 384-token cap. Invalid answers and length stops are misses. Cheap means available locally without an API fee. The two groups also differ in serving and decoding.

## Primary comparison

For each of 4,096 paired splits, hold out two entire quartets per project. No test name crosses the boundary. Rank only the remaining questions, then select five per project. Every candidate sees the same suite. Pick the most accurate hosted model and share ties uniformly. Evaluate the pick on 32 different questions under all four orders. Average over four separate single-order selections with equal weight. This estimates selection using one order per run. The 4,096 splits reuse one bank, so they are not independent trials.

- **Random** uses a seeded shuffle. The same shuffle breaks ties in the other rankings.
- **Hard** takes the most errors among 12 local responses.
- **Split** maximizes local pair disagreements in correctness, summed over the two orders.
- **Stable** takes the most pilots missing both orders.
- **Easy** takes the fewest local mistakes.

**Near** means within four hits of the best held-out score out of 128 calls, or one answer per order on average. **Exact** includes ties for best. Difference is near success minus random in percentage points. The gap measures the loss in held-out accuracy against the best of the four. Smaller and larger compare expected gaps with the random suite in each split and selection order after sharing ties. The observed best on the holdout is an optimistic reference.

| Suite | Near | Difference (pp) | Exact | Mean gap (pp) | Tied pick | Smaller gap | Larger gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random | 73.26% | +0.00 | 61.26% | 2.249 | 51.54% | 0.00% | 0.00% |
| hard | 96.63% | +23.36 | 91.69% | 0.354 | 7.47% | 53.57% | 1.90% |
| split | 60.21% | -13.05 | 44.95% | 3.274 | 43.98% | 26.26% | 51.02% |
| stable | 95.68% | +22.42 | 90.74% | 0.467 | 8.78% | 52.66% | 2.90% |
| easy | 47.24% | -26.02 | 29.20% | 4.431 | 100.00% | 11.91% | 81.27% |


### Does it survive answer rotations?

Near success at 20 questions. The pilots saw neither +2 nor +3. Pooling sums all four orders before selection and costs 80 calls per candidate. The holdout always includes every order. With one response per order the variation includes both order effects and generation noise.

| 20 questions | Original | +1 | +2 | +3 | Pooled |
| --- | --- | --- | --- | --- | --- |
| random | 77.81% | 65.12% | 78.97% | 71.16% | 89.05% |
| hard | 97.97% | 89.39% | 99.59% | 99.54% | 99.93% |
| split | 89.02% | 68.84% | 48.34% | 34.66% | 78.37% |
| stable | 96.93% | 89.10% | 97.51% | 99.19% | 99.54% |
| easy | 46.21% | 45.10% | 49.26% | 48.38% | 51.25% |


### Does suite size change the result?

Mean single-order near success. At size 96 the eligible pool is exhausted and every strategy must agree.

| Questions | Random | Hard | Split | Stable | Easy |
| --- | --- | --- | --- | --- | --- |
| 8 | 58.69% | 93.82% | 52.13% | 91.07% | 45.41% |
| 16 | 68.86% | 96.20% | 58.06% | 93.98% | 46.62% |
| 20 | 73.26% | 96.63% | 60.21% | 95.68% | 47.24% |
| 32 | 82.98% | 97.04% | 68.65% | 96.68% | 53.58% |
| 48 | 91.08% | 98.04% | 79.00% | 97.31% | 67.13% |
| 64 | 95.93% | 99.06% | 83.87% | 98.28% | 78.48% |
| 96 | 99.51% | 99.51% | 99.51% | 99.51% | 99.51% |


### Omit a whole project

Choose using eight questions from each of the other three projects, then evaluate on all 32 in the named project. Each row averages over 256 shuffles and four selection orders. There is only one held-out set per row. Compare within rows because the suite size is now 24.

| Omitted project | Random | Hard | Split | Stable | Easy |
| --- | --- | --- | --- | --- | --- |
| OpenAI Agents SDK | 81.46% | 100.00% | 63.18% | 100.00% | 55.70% |
| Pydantic AI | 71.67% | 100.00% | 53.86% | 100.00% | 31.37% |
| LangGraph | 66.86% | 87.50% | 43.10% | 87.50% | 28.76% |
| Agno | 70.57% | 100.00% | 49.38% | 100.00% | 30.22% |


### Additional controls

These exploratory checks were added after the protocol freeze. First, always choose the same hosted stack regardless of the selection suite. Choosing a fixed policy after seeing these rows would leak evaluation results. Second, compare the difficulty of the selected questions for local and hosted models. Third, remove each hosted model in turn from both selection and evaluation and remeasure the primary contrast among the remaining three. Each comparison has its own reference winner. Differences use unrounded rates.

| Fixed choice | Near | Exact | Mean gap (pp) |
|---|---:|---:|---:|
| gpt-6-luna | 43.80% | 2.78% | 4.111 |
| gpt-6.2-sol | 100.00% | 95.70% | 0.049 |
| glm-5.3-flash | 30.96% | 7.01% | 5.630 |
| glm-5.3 | 5.66% | 0.07% | 8.576 |

| Suite of 20 | Pilot error rate | Hosted error rate |
|---|---:|---:|
| random | 50.40% | 7.33% |
| hard | 74.43% | 20.73% |
| split | 51.24% | 4.82% |
| stable | 71.41% | 18.11% |
| easy | 26.63% | 0.51% |

| Candidate removed | Random near | Hard near | Difference (pp) |
|---|---:|---:|---:|
| gpt-6-luna | 79.96% | 98.89% | +18.92 |
| gpt-6.2-sol | 81.89% | 83.66% | +1.78 |
| glm-5.3-flash | 80.34% | 97.26% | +16.92 |
| glm-5.3 | 77.26% | 96.79% | +19.53 |


## Calls and costs

All right counts defects answered correctly under every tested rotation for that model. Changed compares predicted test identities after undoing the menu shifts, with invalid predictions mapped to an empty string. Each count uses 128 defects.

| Model | Role | Hits | Calls | All right | Changed | Invalid | API USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | candidate | 477 | 512 | 112 | 13 | 13 | 0.0241379 |
| gpt-6.2-sol | candidate | 498 | 512 | 122 | 4 | 0 | 0.1580480 |
| glm-5.3-flash | candidate | 469 | 512 | 110 | 14 | 0 | 0.0127893 |
| glm-5.3 | candidate | 454 | 512 | 100 | 26 | 11 | 0.1346508 |
| Qwen2.5-3B-Instruct-4bit | pilot | 149 | 256 | 45 | 75 | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | pilot | 191 | 256 | 79 | 39 | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | pilot | 73 | 256 | 4 | 124 | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | pilot | 150 | 256 | 43 | 84 | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | pilot | 116 | 256 | 27 | 90 | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | pilot | 84 | 256 | 13 | 105 | 0 | 0.0000000 |


The 2,048 hosted calls used an estimated **$0.329626** of the shared $5 cap at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list rates in the frozen runner. All attempts returned usage. Billing credits and discounts may change the invoice. The 24 invalid replies include 14 length stops and ten other non-answers. All count as misses. The other 1,536 calls ran locally.

The full matrix supports counterfactual comparisons. Running 20 questions on four candidates in a single order requires 80 hosted calls, versus 384 for all 96 available questions. Equal-size random and curated suites use the same number of hosted calls. Local inference, electricity, hardware and the effort of assembling the bank also have costs.

## Reproduce from the repository root

Python 3.12 and the standard library are sufficient for the offline replay. Tests check the frozen bank, isolation of pilot answers, disjoint menus, weighting and corruption detection.

```sh
python3 -m unittest discover -s experiment024
python3 experiment024/replay.py
python3 experiment024/baselines.py
git diff --exit-code -- docs/lab/curation
```

To audit provenance, put the four upstream Git histories under SOURCE_DIR using their repository basenames. See [collection revisions and upstream licenses](../experiment022/README.md#reproduce-without-model-access). The verifier reads source and diffs without importing upstream modules. It checks that the fix changes production Python, adds a named test with an assertion or equivalent check, and introduces exactly one of the four candidate names without simply moving the target.

```sh
python3 experiment024/verify.py SOURCE_DIR
```

All configurations use split `test`. Join `case_id` to the case bank's `id`. Candidate arrays follow the first four rows of scores. Rates are fractions, and `_pp` fields are percentage points.

| Configuration | Rows | Contents |
|---|---:|---|
| `experiment024_cases` | 128 | Original menu, symptom, project, PR, commit, parent, production files and test line |
| `experiment024` | 3,584 | Serialized prompt, answer, status, normalized test identity, usage and cost in units of USD 0.00000001 |
| `experiment024_profiles` | 128 | Three pilot statistics, times eligible and selection counts per policy at size 20 |
| `experiment024_results` | 230 | 210 comparisons across six order settings and 20 project transfer rows |
| `experiment024_scores` | 10 | Stack roles, counts by order, stability and total API cost |

Filter by `mode == "mean"` and `size == 20` for the primary rows. Modes `r0` through `r3` select on one specific order, `pooled` uses all four, and `omit_*` identifies the held-out project. For total spend sum `api_units` in the calls file alone.

### Optional paid collection

Use a separate checkout and follow the [022 model setup](../experiment022/README.md#fresh-collection). Check current tariffs before launching. Keep the credentials and journal private. Use one private OUTPUT folder outside the checkout across all hosted attempts. A new directory starts a separate budget.

```sh
# Once for each of the six local checkpoints
python experiment024/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# All four hosted candidates
python experiment024/hosted.py OUTPUT ENV_FILE
python experiment024/replay.py OUTPUT
python experiment024/audit.py OUTPUT/curation.sqlite
```
