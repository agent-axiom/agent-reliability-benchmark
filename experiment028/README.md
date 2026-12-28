# 028 · Is a Benchmark Better Than a Prior?

[Interactive lab](https://reliability.kosarevsky.dev/lab/prior/) · [Protocol fixed before collection](https://github.com/agent-axiom/agent-reliability-benchmark/blob/1f9f00c1a9d5f7c27f6c18feb61571aa72f5b963/experiment028/PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment028_results/test) · [Data files](../docs/lab/prior/)

**The historical pick won on this bank.** Keeping GPT-6.2 Sol from 027 gave 92.22% mean held-out accuracy. A weighted 20-question benchmark scored 91.38% across 4,096 overlapping splits of 128 new fixes. It changed the pick 597 times. Nine switches helped, 576 hurt and 12 tied. Among six pairs, the test beat the historical rule only for GPT-6 Luna vs GLM-5.3 Flash.

## What would we choose before testing?

[027](../experiment027/) showed how a constant recommendation could look strong in hindsight. We locked in two recommendations from those old answers before collecting a single new one. GPT-6.2 Sol scored highest in 027 with 496 hits in 512 presentations. GLM-5.3 Flash had the lowest estimated API spend over those same presentations. Neither recommendation needs a new call. Here “prior” means the historical accuracy estimate for each candidate.

The new bank contains **128 other fixes**. For each of 4,096 seeded splits we hide 32 questions in intact blocks. The four cloud candidates compete on a short test drawn from the remaining 96. We then evaluate only the selected candidate against the best available result on the hidden questions. Exhaustively collecting all answers makes that comparison possible. The selection rules never read the holdout.

## One decision among four candidates

At size 20 every short test uses 5 questions per project, each in four answer orders, for 80 calls per candidate. We compare five rules at the same split.

- **Prior** uses the leader from 027.
- **Cheapest** uses the lowest total estimated cost from 027. Actual token lengths matter, so this can differ from the lowest unit price.
- **Random** samples uniformly within projects and chooses the highest accuracy.
- **Weighted** uses 12 local responses to rank each eligible question by difficulty. Split the 24 eligible questions per project into three tiers of eight. Sample three hard, one middle and one easy, giving each tier one third of the project score.
- **Blend** uses exactly the Weighted answers. Combine 20 parts historical accuracy with n parts weighted accuracy, where n is the short test size. At n = 20 it is a 50/50 average. We fixed the strength in advance.

Break score ties by lower historical spend, then model order. Measure **regret** as the best held-out accuracy minus the chosen accuracy in percentage points. Count a joint winner as a best pick. Gain over Prior is the difference in mean held-out accuracy. The primary comparison is Weighted vs Prior at size 20 with all four candidates. A positive gain is success.

| Rule | Accuracy | Regret (pp) | Gain (pp) | Best pick | API calls | Mean USD |
| --- | --- | --- | --- | --- | --- | --- |
| Prior | 92.22% | 0.091 | +0.000 | 92.50% | 0 | $0.00000 |
| Cheapest | 88.72% | 3.587 | -3.496 | 13.23% | 0 | $0.00000 |
| Random | 90.74% | 1.571 | -1.480 | 67.07% | 320 | $0.05085 |
| Weighted | 91.38% | 0.929 | -0.838 | 78.76% | 320 | $0.05335 |
| Blend | 92.22% | 0.092 | -0.001 | 92.48% | 320 | $0.05335 |

A switch counts only when a rule chooses a different model from Prior. Better, equal and worse compare held-out hits after switching. Two strategies can have the same number of best picks but incur different losses when wrong.

| Rule | Kept prior | Better | Equal | Worse | First better seed | First worse seed |
| --- | --- | --- | --- | --- | --- | --- |
| Prior | 4096 | 0 | 0 | 0 | — | — |
| Cheapest | 0 | 272 | 296 | 3528 | 6 | 0 |
| Random | 2931 | 39 | 35 | 1091 | 32 | 0 |
| Weighted | 3499 | 9 | 12 | 576 | 253 | 3 |
| Blend | 4095 | 0 | 0 | 1 | — | 912 |

### Two decisions you can replay

Use the default four candidates, Weighted and 20 questions in the [lab](https://reliability.kosarevsky.dev/lab/prior/). Seed **3** selected Flash after a tie at the top. It answered 113 of 128 held-out presentations correctly, against 119 for Sol. Seed **253** selected Flash outright. This time it beat Sol by 111 to 109.

**Exploratory tie check.** There were 257 splits with a tie for first on the short test. They contributed −0.341 points to the overall difference. Splits with a single leader contributed −0.497 points. Keeping Sol whenever it shared first place would undo 234 switches and recover 0.311 points. The remaining deficit would still be 0.527 points. Run `diagnostic.py` to reproduce the decomposition.

**Why the prior was hard to beat.** Sol already picked up 92.50% of best-or-tied finishes. Even perfect advance knowledge of the held-out winner could add just 0.091 points on average. Blend tracked Prior on 4,095 of 4,096 splits. Its one change cost seven correct presentations at seed 912. The two aggregate accuracies round to the same value.

## When does the candidate set matter?

The six pair comparisons and size sweep are secondary. Each entry below measures **gain over that group's own Prior** in percentage points. A negative value means the new choice lost accuracy. For two candidates, excluding one strong model can change the decision completely.

| Candidates | Prior pick | Cheapest | Random | Weighted | Blend |
| --- | --- | --- | --- | --- | --- |
| gpt-6-luna vs gpt-6.2-sol | gpt-6.2-sol | -5.421 | -0.769 | -0.294 | -0.001 |
| gpt-6-luna vs glm-5.3-flash | gpt-6-luna | +1.925 | +1.425 | +1.477 | +0.514 |
| gpt-6-luna vs glm-5.3 | gpt-6-luna | +0.000 | -0.596 | -0.632 | -0.006 |
| gpt-6.2-sol vs glm-5.3-flash | gpt-6.2-sol | -3.496 | -1.048 | -0.619 | +0.000 |
| gpt-6.2-sol vs glm-5.3 | gpt-6.2-sol | -7.619 | -0.628 | -0.231 | +0.000 |
| glm-5.3-flash vs glm-5.3 | glm-5.3-flash | +0.000 | -0.453 | -0.401 | -0.081 |

**The exception was Luna vs Flash.** The historical score favored Luna. Weighted gained 1.477 points over that choice. Always choosing the cheaper Flash gained 1.925 points at zero additional evaluation cost. This result is sensitive to output failures. Luna reached the token limit 21 times. Flash led by 10 hits on all 512 presentations but only by two (446 vs 444) on the 491 where both gave valid answers. This is a descriptive full-bank check with a different denominator.

For all four candidates together, these are the gains as we increase the test budget.

| Questions | Cheapest | Random | Weighted | Blend |
| --- | --- | --- | --- | --- |
| 16 | -3.496 | -1.824 | -1.389 | -0.006 |
| 20 | -3.496 | -1.480 | -0.838 | -0.001 |
| 32 | -3.496 | -0.867 | -0.272 | +0.000 |
| 48 | -3.496 | -0.361 | -0.043 | +0.000 |

## Cost of collecting evidence

Each new decision costs the sum of the actual token charges for the sampled calls, averaged over splits. The comparison treats the historical results as already available and excludes the held-out audit and the cost of running the local pilots. Weighted and Blend share the same responses. Multiplying per-decision cost by the number of overlapping splits would overstate what we spent.

The complete run collected **3,584 fresh responses**. At [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list rates the 2,048 completed hosted requests cost an estimated **$0.3256499**. All requests returned usage. The shared ledger closed at **$0.3256499 of $5**, with no open reservations. Actual billing can differ.

## New responses

| Model | Role | Hits | Calls | 028 accuracy | 027 prior | Invalid | Estimated API USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | candidate | 444 | 512 | 86.72% | 93.36% | 21 | 0.0277418 |
| gpt-6.2-sol | candidate | 472 | 512 | 92.19% | 96.88% | 0 | 0.1543360 |
| glm-5.3-flash | candidate | 454 | 512 | 88.67% | 90.62% | 0 | 0.0126113 |
| glm-5.3 | candidate | 433 | 512 | 84.57% | 88.28% | 9 | 0.1309608 |
| Qwen2.5-3B-Instruct-4bit | pilot | 139 | 256 | 54.30% | — | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | pilot | 189 | 256 | 73.83% | — | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | pilot | 69 | 256 | 26.95% | — | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | pilot | 134 | 256 | 52.34% | — | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | pilot | 120 | 256 | 46.88% | — | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | pilot | 94 | 256 | 36.72% | — | 0 | 0.0000000 |

Six local MLX models choose among four letter tokens for two answer orders. The hosted models return free text with a 384-token cap for each of four rotations. Invalid answers and length stops count as misses. The roles, decoding and order counts differ across groups. Only the four hosted models enter the decision. Hosted model IDs are provider aliases.

## What this establishes

Each question asks which test a real patch added, given a short English symptom and four candidate test names from one project. We selected 32 fixes each from OpenAI Agents Python, Pydantic AI, LangGraph and Agno. We grouped related fixes in blocks of four and balanced correct positions within each block. A Git diff and the test source verify the label. The names can provide lexical clues. We did not execute historical test suites or measure an agent's ability to fix code.

No previous commit, pull request or test name is reused. The four projects and response format are familiar. This is a disjoint sample from the same repositories, without a chronological cutoff. The difficulty mix can change between banks. The 4,096 splits share questions and all rotations share labels. They describe this finite bank and do not provide independent replications. API cost is one input to a deployment decision. The experiment does not assign a cash value to a mistake.

After freezing the protocol we corrected the provenance link for P079. The Git subject cites issue 8029 before [PR 8057](https://github.com/langchain-ai/langgraph/pull/8057). The only changed case field was its PR number. Prompts, labels, split assignments and scoring stayed identical.

## Reproduce

From the repository root, Python 3.12 with the standard library is enough for offline replay. CI regenerates the released tables and checks for differences.

```sh
python3 -m unittest discover -s experiment028
python3 experiment028/replay.py
python3 experiment028/diagnostic.py
git diff --exit-code -- docs/lab/prior
```

To recheck the evidence with local Git histories, run `python3 experiment028/verify.py SOURCE_ROOT`. Provide the four repository folders by their GitHub basenames under SOURCE_ROOT, with the pinned commits and their parents. The [protocol](PROTOCOL.md) specifies the seeded draws. [Design](design.py) pins the historical scores and the case file by digest.

### Data dictionary

All configurations use split `test`. Join cases by `id` to `case_id`. Monetary units in fields ending in `_units` are USD 0.00000001. Sum only `api_units` in the responses to reproduce the completed hosted cost.

| Configuration | Rows | Description |
|---|---:|---|
| `experiment028_cases` | 128 | Symptom, menu, test, source locations and commit IDs |
| `experiment028` | 3,584 | Prompt, normalized letter or empty output, prediction, status, correctness, tokens and cost |
| `experiment028_profiles` | 128 | Pilot errors, eligibility and selection counts at size 20 |
| `experiment028_scores` | 10 | Fresh scores and hosted 027 prior hits and costs |
| `experiment028_results` | 140 | 7 candidate sets × 4 sizes × 5 policies |

In the results, `picks` follows the order of `candidates`. The two static rules repeat for each size for comparison. Rates are fractions, `_pp` means percentage points and `cost_usd` is a mean. The fields `first_better` and `first_worse` are the earliest seeds for a helpful or harmful switch, or null when none occurred.

### Optional fresh collection

Use a separate checkout and the [022 setup](../experiment022/README.md#fresh-collection). Check pricing before collecting. Use the same private OUTPUT directory outside the checkout for all models and retries. Changing the directory starts a new budget. Replay with an OUTPUT argument writes new local results.

```sh
# Once per local checkpoint
python experiment028/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# All hosted candidates share one journal
python experiment028/hosted.py OUTPUT ENV_FILE
python experiment028/replay.py OUTPUT
python experiment028/audit.py OUTPUT/prior.sqlite
```
