# 023 · Can Harder Tests Make Benchmarks More Reliable?

[Interactive lab](https://reliability.kosarevsky.dev/lab/difficulty/) · [Protocol frozen before inference](https://github.com/agent-axiom/agent-reliability-benchmark/blob/a53a90a9ce06133cc02c4f3ca257c8b210b5683d/experiment023/PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment023_results/test) · [Raw files](../docs/lab/difficulty/)

**Hard questions helped in the primary run. The advantage almost disappeared on the second order.** On 20 questions, the hard suite selected a model within one correct answer of the best on 32 held-out questions 97.73% of the time, versus 83.28% for random sampling. On the other fresh order those rates were 87.47% and 87.42%. The exact-match advantage persisted there (63.71% versus 57.42%).

Selection ties fell from 70.73% to 4.15% in the primary run. GPT-6.2 Sol solved all 128 primary items, so it could only win or tie for first. This makes breaking ties particularly valuable. The same 20 hard questions per split were used for the second order. We have only one completion per menu, so we cannot isolate the effect of order from sampling noise.

**Can twenty replace one hundred?** In the separate 16-question check, the hard suite reached 100% versus 99.72% for random 100. Both were close to the ceiling. This is insufficient evidence of equivalence or guaranteed savings on other projects. Use a small curated suite for screening and keep a separate validation set across multiple orders.

**Which result warrants a follow-up?** When only the six local models supplied difficulty estimates, the four hosted candidates improved from 83.60% to 88.97% on the primary order. The candidate models had no role in that ranking. A useful next check would freeze this rule on an entirely new bank.

## How to read these results

We used [022](../experiment022/) as the pilot. For each paraphrased symptom, identify the test added in the corresponding fix among four names. The 128 real fixes come from OpenAI Agents Python, Pydantic AI, LangGraph and Agno. [Provenance, licenses and verification](../experiment022/README.md#reproduce-without-model-access) describe the Git evidence. No historical tests were run. This task measures attribution, with no claim about debugging, agent safety or deployment readiness.

We shifted each menu left by two and three positions for 2,560 new responses. Each strategy selects questions according to prior answers only, then picks the most accurate stack using fresh answers. We split entire four-question blocks to keep test names on one side. All selection strategies use the same validation questions for each seed. The holdout contributes nothing to the ranking of the eligible pool. The same prompts and candidates recur across strategies.

**Near** means at most one answer behind the best candidate on the holdout. **Exact** includes matching a tied best score. **Difference** measures near success relative to random sampling. Smaller and larger compare expected accuracy gaps against that same reference on each split. A tie at selection assigns equal probability to every leader. Rates average 4,096 overlapping splits of this fixed bank. They do not describe 4,096 independent trials. The best possible choice after seeing a small holdout is optimistic.

## Twenty against twenty

Five questions per framework, with 32 separate questions for evaluation. Hard uses the largest number of errors among all 20 pilot responses per question. Cloud split prioritizes disagreements in correctness between hosted model pairs. Local hard uses errors among the 12 local pilot responses. Easy reverses the hard ranking. Random sampling and tied rankings share the same seeded order.

| Suite | Near | Difference (pp) | Exact | Mean gap (pp) | Tied pick | Smaller gap | Larger gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random 20 | 83.28% | +0.00 | 66.27% | 1.875 | 70.73% | 0.00% | 0.00% |
| hard 20 | 97.73% | +14.45 | 97.73% | 0.175 | 4.15% | 58.91% | 0.37% |
| split 20 | 97.71% | +14.43 | 97.71% | 0.196 | 4.22% | 58.89% | 0.46% |
| local 20 | 88.97% | +5.70 | 72.04% | 1.294 | 67.63% | 37.40% | 16.09% |
| easy 20 | 63.84% | -19.44 | 39.67% | 3.955 | 100.00% | 4.91% | 80.37% |


### What went into the suites?

We added this composition check after inspecting the pilot statistics. Only 18 of 128 questions had a hosted disagreement in the pilot. A boundary tie means that the fifth and sixth questions had equal ranking scores in one project, so the seeded order determined inclusion. This differs from a tie between candidate models.

| Ranking | Pilot errors per question (of 20) | Questions with hosted disagreement (of 20) | Project cutoffs tied |
|---|---|---|---|
| random | 6.35 | 2.80 | — |
| hard | 9.20 | 7.92 | 69.49% |
| split | 7.73 | 12.31 | 94.45% |
| local | 8.90 | 5.08 | 62.68% |
| easy | 3.75 | 0.06 | 67.88% |

### Changing the order and suite size

Near rates for three order conditions below. The +2 and +3 completions were each collected once. Differences can reflect decoding variability as well as presentation.

| 20 tests | Primary +2 | Repeat +3 | Shift +2 to +3 |
| --- | --- | --- | --- |
| random | 83.28% | 87.42% | 93.76% |
| hard | 97.73% | 87.47% | 100.00% |
| split | 97.71% | 87.99% | 99.91% |
| local | 88.97% | 94.76% | 96.66% |
| easy | 63.84% | 70.43% | 82.12% |

Near rates under the primary +2 order. At 96 the entire eligible pool is used and every policy must agree.

| Tests | Random | Hard | Cloud split | Local hard | Easy |
| --- | --- | --- | --- | --- | --- |
| 8 | 71.38% | 96.85% | 70.27% | 75.13% | 57.27% |
| 16 | 80.51% | 97.73% | 97.17% | 86.19% | 63.29% |
| 20 | 83.28% | 97.73% | 97.71% | 88.97% | 63.84% |
| 32 | 88.94% | 97.88% | 97.96% | 96.87% | 69.76% |
| 48 | 93.06% | 97.92% | 98.32% | 97.92% | 76.53% |
| 64 | 95.77% | 98.11% | 98.57% | 98.17% | 84.14% |
| 96 | 99.39% | 99.39% | 99.39% | 99.39% | 99.39% |

### Pilots separate from candidates

Here the six local pilot models rank questions for four hosted candidates. Compare only within this table because removing six candidates changes the selection problem.

| Suite | Near | Difference (pp) | Exact | Mean gap (pp) | Tied pick | Smaller gap | Larger gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random 20 | 83.60% | +0.00 | 66.53% | 1.803 | 70.43% | 0.00% | 0.00% |
| local 20 | 88.97% | +5.38 | 72.04% | 1.294 | 67.63% | 36.82% | 16.24% |

### Can twenty replace one hundred?

The reference is now 100 random questions. Holding out one intact quartet per project leaves 112 eligible questions and 16 for evaluation. One answer is now 6.25 percentage points. Compare rows within this table. The mean gap and exact score also show how much the tolerance matters.

| Suite | Near | Difference (pp) | Exact | Mean gap (pp) | Tied pick | Smaller gap | Larger gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random 100 | 99.72% | +0.00 | 99.61% | 0.043 | 0.83% | 0.00% | 0.00% |
| random 20 | 94.14% | -5.58 | 77.26% | 1.875 | 70.51% | 0.05% | 44.14% |
| hard 20 | 100.00% | +0.28 | 100.00% | 0.000 | 0.00% | 0.78% | 0.00% |
| split 20 | 99.90% | +0.18 | 99.90% | 0.037 | 0.20% | 0.78% | 0.20% |
| local 20 | 96.03% | -3.69 | 77.16% | 1.685 | 87.48% | 0.05% | 45.90% |
| easy 20 | 85.67% | -14.05 | 56.59% | 3.875 | 100.00% | 0.00% | 87.35% |


### Sensitivity to the perfect score

After seeing Sol’s perfect primary score, we reran the 20-question primary calculation excluding it from both selection and the held-out oracle. We retained all pilot scores and the same suites. The hard advantage was still 11.36 points. The cloud split advantage shrank to 1.12 points, and its mean gap exceeded random sampling. This is an exploratory check. Run `python3 experiment023/sensitivity.py` to reproduce it.

| Ranking | Near | Difference (pp) | Exact | Mean gap (pp) |
|---|---|---|---|---|
| random | 84.15% | +0.00 | 60.57% | 2.156 |
| hard | 95.51% | +11.36 | 76.16% | 0.911 |
| split | 85.28% | +1.12 | 66.19% | 3.116 |
| local | 95.56% | +11.41 | 75.70% | 0.921 |
| easy | 70.64% | -13.51 | 42.83% | 3.381 |

## Fresh calls and cost

All hit counts use 128 defects per order. Both counts questions answered correctly twice. Changed means different test identities, including an empty prediction for invalid output. Hosted models return free text with a 384-token ceiling. Local MLX adapters pick the best of four single letter tokens. A comparison includes the decoding setup. Of 2,560 responses, six hit the token limit and five failed the format check. All eleven count as misses.

| Model | +2 | +3 | Both | Changed | Invalid | API USD |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | 123 | 126 | 122 | 5 | 5 | 0.0102330 |
| gpt-6.2-sol | 128 | 127 | 127 | 1 | 0 | 0.0775600 |
| glm-5.3-flash | 125 | 125 | 123 | 5 | 0 | 0.0058767 |
| glm-5.3 | 118 | 121 | 113 | 13 | 6 | 0.0655488 |
| Qwen2.5-3B-Instruct-4bit | 74 | 71 | 42 | 78 | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | 104 | 99 | 83 | 37 | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | 34 | 35 | 3 | 125 | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | 68 | 68 | 32 | 93 | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 60 | 63 | 33 | 81 | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | 47 | 39 | 18 | 100 | 0 | 0.0000000 |

All 1,024 hosted calls matched the private ledger. No retries or unconfirmed charges. Token usage at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list prices totaled **USD 0.1592185** against one USD 5 cap. The 1,536 local calls have no API cost. This excludes hardware, energy and the previous pilot. Credits and caching can change the actual invoice. A 20-question selection instead of 100 uses 80% fewer calls at selection time. Collecting a pilot from scratch can cost more than those savings.

## Replay

From the repository root with Python 3.12 and the standard library, run the following. The tests also check holdout isolation with the held-out pilot metadata removed.

```sh
python3 -m unittest discover -s experiment023
python3 experiment023/replay.py
python3 experiment023/composition.py
git diff --exit-code -- docs/lab/difficulty
```

[Five JSONL files](../docs/lab/difficulty/) use the Hugging Face split `test`. Join `case_id` to the bank’s `id`. The original pilot data are pinned by digest in [design.py](design.py).

| Configuration | Rows | Contents |
|---|---:|---|
| `experiment023_cases` | 128 | Git provenance, original menu and pilot counts |
| `experiment023` | 2,560 | Fresh answers, serialized prompt, judgment, usage and cost units of USD 0.00000001 |
| `experiment023_scores` | 10 | Candidate order for all pick-share arrays and model totals |
| `experiment023_results` | 125 | 105 main comparisons, 14 hosted-only comparisons and 6 rows for the 100-question comparison |
| `experiment023_frequency` | 128 | Times eligible and selected per policy at size 20 with 32 held out |

The `mode` field distinguishes `primary`, `repeat`, `shift`, `cloud_only` and `hundred`. Rates and selection shares are fractions. Fields ending in `_pp` use percentage points. For total spend, sum `api_units` in the calls file only.

### Optional new inference

Use a separate checkout and follow the [022 model setup](../experiment022/README.md#fresh-collection). Verify rates before paid calls. Keep a single private OUTPUT folder outside the checkout for all requests and attempts. A different directory creates a new budget. Keep the key file and ledger private.

```sh
python experiment023/hosted.py OUTPUT ENV_FILE
# Once per local checkpoint
python experiment023/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
python experiment023/replay.py OUTPUT
python experiment023/audit.py OUTPUT/difficulty.sqlite
```
