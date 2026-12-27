# 015 · Can an Agent Buy the Right Information?

[Interactive lab](https://reliability.kosarevsky.dev/lab/information/) · [Full results](RESULTS.md) · [Hugging Face decisions](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment015/test) · [Scores](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment015_scores/test) · [Pairs](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment015_pairs/test)

## Findings

**At standard prices, always checking the proposed test cost 25.6% less per correct resolution than letting the four hosted models choose.** The direction reversed on six local MLX configurations. This compares simulated operational losses. Real model calls cost about $1.02 for the entire experiment.

|Group and strategy|Correct|Wrong or invalid|Deferred|Mean loss per attempt|Loss per correct resolution|
|---|---:|---:|---:|---:|---:|
|Hosted · agent chooses|242|12|2|4.94|5.22|
|Hosted · always probe|245|11|0|3.72|3.89|
|Hosted · always scan|256|0|0|8.00|8.00|
|Local · agent chooses|209|116|59|18.04|33.14|
|Local · always probe|172|212|0|24.08|53.77|
|Local · always scan|306|78|0|16.12|20.24|

The hosted comparison uses totals of 952/245 versus 1,264/242. Always probing fixed 11 unsuccessful decisions but lost eight previously correct ones. Three agent decisions hit the output limit. Excluding those three pairs as a sensitivity check leaves 243 versus 242 correct and 3.73 versus 4.73 loss per correct resolution. These small accuracy differences are descriptive. For GPT-6.2 Sol, all four errors at standard prices would have been resolved by the probe. GPT-6 Luna would have traded two deferrals and zero errors for three errors. The pooled cost saving can mask different risk profiles.

**Does a lower price change the decision?** When the scan price fell from eight units to one, hosted scan purchases rose from 79 to 178 out of 256. Local purchases went from 79 to 82 out of 384. In [one matched GPT-6.2 Sol pair](https://reliability.kosarevsky.dev/lab/information/?pair=gpt-6.2-sol/T11/0&menu=discount_scan#detail) the model submitted the wrong test at standard prices and bought the scan when discounted. It then selected the right test.

**Is the spending well targeted?** At standard prices the hosted models bought a diagnostic or expert review on 17/26 wrong proposals and 123/230 correct ones. An exploratory check reassigns the same actions within a model and option mapping, keeping fees fixed. Mean loss per hosted decision was 4.94 versus an expected 5.57 under reassignment. Local results were 18.04 versus 17.86. See the [tables and calculation](RESULTS.md) for all tariffs.

**Interpretation.** The held-out rule minimized mean loss on other defects. At standard prices it deferred 320/640 cases and resolved 295 correctly, compared with 61 deferrals and 451 correct for the agents. Even a perfect reviewer costs more than deferral here. Compare coverage alongside the loss metrics. The five fixed policies are pre-specified comparisons. Highlighting the best performer within a group is retrospective.

Model size, quantization and output constraints varied. Qwen3 1.7B returned A on every pricing call. Phi-4 mini chose C on 305/320. The action mapping rotated, so raw position preferences could resemble a diverse policy. These findings apply to the tested configurations. They cannot isolate the effect of running locally.

## Protocol fixed before collection

For each of the 16 historical [SDK regressions](../docs/lab/transfer/experiment008-cases.jsonl), each of ten [014 configurations](../experiment014/) predicts which of four tests failed from the symptom and shortened test names. Four cyclic orders place the answer at every position. No passes are disclosed initially. The same proposal is used in five independent decisions. Only prices change. Option letters rotate across tasks independently of prices. Each action appears at each letter 12 or 13 times per 64 decisions.

|Menu|Submit|Probe|Scan|Review|Defer|Wrong penalty|
|---|---:|---:|---:|---:|---:|---:|
|Standard|0|2|8|12|10|40|
|Low risk|0|2|8|12|10|4|
|Discount scan|0|2|1|12|10|40|
|Discount review|0|2|8|1|10|40|
|Discount defer|0|2|8|12|1|40|

- Submit commits to the proposal. Probe reveals only the recorded result of that test. Scan reveals all four results. Each diagnostic ends with a fresh model choice. A wrong choice still costs the full penalty.
- Review buys a guaranteed correct resolution by assumption. Defer leaves the incident unresolved at the stated fee. No real expert, deployment, purchase or test execution is involved.
- The model is asked to minimize expected loss. Loss is the fee plus the wrong penalty for a wrong or invalid final test. An invalid action costs the wrong penalty with no resolution. An invalid proposal makes submit invalid and probe checks A. An invalid unused branch has no effect on the selected path.
- Both diagnostic responses are collected once per proposal even when unused. They see the original case, proposal and the corresponding results only. The five price decisions never see the diagnostic outputs or one another. This measures the choice of information under a fixed diagnostic procedure. It assumes the final test selection is independent of price given the purchased evidence.
- 10 models × 16 cases × 4 orders × 8 calls = 5,120 fresh generations, yielding 3,200 pricing decisions. Each group shares one proposal and two diagnostic answers. All fees and penalties are synthetic units, separate from the $5 hosted inference cap.

## Endpoints

Report total loss divided by correct resolutions (including review), alongside mean loss per attempt, wrong decisions, unresolved deferrals and autonomous resolutions. No resolutions means an undefined ratio. Always deferring can reduce loss without solving anything. Compare with all five fixed strategies on the same branch outputs. Report regret against a hindsight lower bound that can pick the cheapest realized path for each decision. This bound cannot be deployed.

For each change from standard, count switches toward and away from the discounted action (submit for low risk). Report purchase rates conditional on whether the original prediction was right or wrong. Compare selected loss to a fixed policy chosen on the other 15 defects for the same model and tariff, minimizing mean loss with ties resolved in table order. Never use a held-out defect's rotations to choose its baseline. Report all results as descriptive within this cohort. The same 16 defects, one draw per branch and differing decoding methods limit generalization.

## Reproduction

[Protocol commit](https://github.com/agent-axiom/agent-reliability-benchmark/commit/d15689e) recorded locally before inference. See the [SDK evidence](../docs/lab/transfer/experiment008-cases.jsonl) and [upstream license](../experiment005/UPSTREAM-LICENSE). Recalculate every score on Python 3.11+ with the standard library and assertions enabled.

```sh
python3 -m unittest discover -s experiment015
python3 experiment015/replay.py
python3 experiment015/report.py
git diff --exit-code -- docs/lab/information experiment015/RESULTS.md
```

For a new run, use a new output directory and the same model directories as 014. Use one directory named after each entry of LOCAL in [the cohort](../experiment001/protocol.py), with its mlx-community Hugging Face weights and a file named revision containing the pinned commit. Collection used Python 3.12.11, mlx 0.33.0, mlx-lm 0.32.2, transformers 5.27.1 and tokenizers 0.23.3. Keep OPENAI_API_KEY and ZAI_API_KEY in a private environment file. Reuse the same OUTPUT directory on a hosted retry to preserve reservations. A fresh run can yield different choices. Hosted revision strings can be mutable identifiers.

```sh
# Repeat once for each local model on Apple silicon
python experiment015/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Paid step. Shared $5 cap over all four hosted models.
python experiment015/run.py cloud OUTPUT ENV_FILE
python experiment015/replay.py OUTPUT
python experiment015/report.py
```

### Data guide

- [Decisions](../docs/lab/information/experiment015.jsonl) are unique by model and id. Join case_id to the 008 id. Rotate test names left by rotation to recover A–D. decision stores the letter of the pricing choice, action its decoded meaning. Proposal, probe_choice and scan_choice store test letters. Reconstruct the menu with [lab.py](lab.py).
- The five rows for a model, defect and rotation repeat proposal and diagnostic codes and their token counts. For API totals sum api_units, in 10⁻⁸ USD at the [configured rates](../cloud/protocol.py). The three shared calls are charged only on standard. API amounts by menu therefore reflect bookkeeping. All simulated losses exclude inference costs.
- [Scores](../docs/lab/information/experiment015-scores.csv) aggregate over 64 decisions per model and tariff. diagnostic counts probe and scan. purchase also counts review. The suffixes right and miss refer to proposal correctness. Fixed-strategy losses use the same potential outcomes as the agent. baseline is the policy trained on other defects. oracle_loss is the hindsight minimum.
- [Pairs](../docs/lab/information/experiment015-pairs.csv) count branch accuracy once per proposal and paired transitions for each change from standard. Numeric costs use all trials. Invalid choices remain in the data.

### Call audit

The 2,048 completed hosted requests cost an estimated $1.0188593 at configured token rates before discounts. One additional GLM-5.3-Flash scan attempt on T13, rotation 3, returned no usage. Its identical retry completed. The ledger retained a $0.0011661 reservation for that attempt, bringing the accounted amount to $1.0200254 under the shared $5 cap. The final provider invoice may differ. The 3,072 local calls incurred no API fees.

Of the hosted menu decisions, 14 GLM-5.3-Flash and four GLM-5.3 responses reached the output limit. They remain charged as errors. The [hosted adapter](../chaos/hosted.py) uses constrained JSON for OpenAI and tool responses for GLM. The [local adapter](../chaos/local.py) uses masked one-token selection. Any comparison combines model, interface and decoding differences.
