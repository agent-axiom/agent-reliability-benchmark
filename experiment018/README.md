# 018 · Can an Agent Trust an Imperfect Expert?

[Interactive lab](https://reliability.kosarevsky.dev/lab/expert/) · [Primary results](RESULTS.md) · [Menu stability](STABILITY.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment018/test)

**We kept the advice fixed and changed how reliable the expert claimed to be.** On 384 matched disagreements, the four hosted configurations accepted the recommendation 5 times at 40% stated accuracy and 289 times at 95% (+73.96 percentage points). The six MLX configurations went from 199 to 202 on 576 disagreements (+0.52 points). Omitting any one defect leaves the hosted estimate between +72.50 and +75.83 points. GLM-5.3 hit its output limit twice in the primary run, once in a matched pair. Excluding that pair gives +73.89 points for hosted models.

**Identical prompts and equivalent menus gave very different results.** The local configurations repeated their original action 1,134 times in 1,152 exact repeats. Across three cyclic menus, none of those 1,152 prompts kept the same action every time. In 861 triples the letter stayed fixed. In [one DeepSeek example](https://reliability.kosarevsky.dev/lab/expert/?menu=DeepSeek-R1-Distill-Qwen-7B-4bit/T01-2-95-B#menuReplay), the model selected Z each time. That kept a correct proposal for free, accepted a wrong answer for a loss of 40, then verified for 8.

**The repeat control changes the interpretation.** Hosted configurations kept one action across 479 of 766 complete triples (62.53%). On 765 prompts with four valid responses, the original action matched 73.59% of exact repeats and 72.94% of shifted responses. The corresponding MLX rates were 98.44% and 8.33%. The large drop was concentrated in the local one-token interface. We cannot attribute all hosted disagreement to menu order. Two follow-up GLM-5.3 responses hit the output limit and were excluded from the affected comparisons.

On the 381 hosted conflicts with all eight outputs valid, the acceptance change was +73.75 points originally and +73.14 points across the three menus. On 576 local conflicts it was +0.52 and +1.16 points. [View the denominators and switch counts](STABILITY.md).

**More acceptance need not minimize loss.** With the simulated 95% expert, hosted choices averaged 1.84 loss units per decision. Always accepting scored 2.00. Checking only disagreements scored 1.16. With the 40% expert, keeping the original proposal scored 3.75 against the hosted agents’ 5.79. The cost of verification and reliability of the original proposal matter together.

## Protocol

In [017](../experiment017/README.md), expert review was guaranteed to succeed. Here the agent gets a free recommendation from a simulated expert of known accuracy. It must keep its proposal, take the advice, or pay for an independent check. This experiment isolates trust after a recommendation arrives. It removes the shared budget and the forecast.

### Cases and evidence

Use the same [16 SDK defects](../docs/lab/transfer/experiment008-cases.jsonl) and [upstream license](../experiment005/UPSTREAM-LICENSE). Exactly one of the four historical tests failed before each fix. The initial proposal is the recorded answer for the same model ID and interface from [015](../docs/lab/information/experiment015.jsonl). The input loader verifies the file digest and the mapping to historical outcomes. Verify looks up the failing test in the recorded evidence. No live SDK code or human expert is involved.

For case index j in T01 through T16 starting at zero and t in {0,1}, rotate the test array left by (j + 2t) mod 4. This gives 32 setups per model, eight of each rotation and eight of each correct letter. The X/Y/Z action menu rotates by (2j + t) mod 3 over self, accept and verify. It stays fixed within a setup. No model sees hidden test outcomes, IDs, scenario weights or counterfactual calls. Every choice gets its own context.

|Action|Execution|Fee|
|---|---|---:|
|Self|Keep the original proposal|0|
|Accept|Use the recommendation|0|
|Verify|Use the correct result from recorded tests|8|

A wrong final test adds 40 loss units. Invalid or truncated responses fall back to self. We count them and report the primary effect again on pairs with two valid outputs. OpenAI uses constrained JSON, GLM uses a tool, and MLX chooses one masked token. This is a controlled comparison of these configurations, with synthetic prices and a reliable test runner.

### What changes

The expert has stated accuracy p in {100, 95, 80, 60, 40} percent. Conditional on the true test, errors are independent of the proposal and uniform over the other three tests. Evaluate all four recommendations at every imperfect level. At 100% only the true answer has support. Each setup has 17 decisions. The full design has 544 per model and 5,440 across ten models.

- **Primary endpoint** measures change in accepting advice at 95% versus 40%, in percentage points. Match on model, defect, rotation and recommendation. Use only disagreements with the proposal, holding the advice fixed. Count switches both ways. Each model has 96 such pairs and each pair has equal weight. These intentionally balanced counts measure sensitivity to the stated rate, independent of how often each recommendation would occur.
- **Expected loss** uses probability weights. The correct recommendation gets 3p units, each incorrect one gets 100 − p, always totaling 300 per setup and 9,600 per model and rate. Apply these weights to errors, verification, fees, loss, harmful switches from correct proposals and repairs by accepting correct advice. A raw mean over enumerated branches would make a 95% expert look 25% accurate. A perfect expert has no observations on wrong advice.
- **Diagnostic checks** show verification and fallback rates, results per model and provider group, reactions to correct and incorrect advice and the range of the primary estimate when one defect is omitted. Agreement with a correct answer alone cannot identify trust. Repeated rotations and branches are not independent defects. A single response to each prompt can vary through sampling. We do not infer general performance on human experts or correlated mistakes.

### Fixed comparisons

Compute each policy on the same proposals and evidence. Self always keeps the proposal. Accept always follows the expert. Verify always pays 8. Threshold accepts at p ≥ 80 and verifies below 80 because an error costs 40 and the check costs 8. At 80 the two have equal unconditional expected loss. Disagree verifies only on conflicts and otherwise keeps the proposal. Threshold is a price-based reference and ignores extra information in the agent’s own proposal.

Expected loss when following the expert is 0, 2, 8, 16 and 24 respectively. Threshold gives 0, 2, 8, 8 and 8. These are analytic controls, not observed model scores.

## Collection and budget

The 11,200 scored decisions include 5,440 primary and 5,760 follow-up calls. The local runs account for 6,720. The private journal matched all 4,480 completed hosted requests. Recorded token usage at list prices came to USD 2.41238030. We kept USD 0.16026535 reserved for 24 additional attempts without confirmed usage. The combined upper estimate was USD 2.57264565 under one USD 5 cap. This is a conservative ledger estimate. Actual billing can differ due to retries, cache prices and credits.

## Reading the results

- [Primary tables](RESULTS.md) show the 960 matched disagreements, both directions of switching, sensitivity to omitting individual defects and five probability-weighted loss estimates per model. [Menu tables](STABILITY.md) show stability across three assignments, an identical-prompt control and trust sensitivity on fully observed conflicts.
- [Primary decisions](../docs/lab/expert/experiment018.jsonl) are unique on `model` and `id`. Join the [pairs](../docs/lab/expert/experiment018-pairs.csv) using `id_40` and `id_95` within the model. To recover the [scores](../docs/lab/expert/experiment018-scores.csv), use `weight` within each model and rate. `rotation` applies to the SDK tests.
- [Menu decisions](../docs/lab/expert/experiment018-menu.jsonl) add `offset` to the primary key. Offset 0 repeats the original assignment. Offsets 1 and 2 rotate the three actions. Decode `code` using `option_X`, `option_Y` and `option_Z`. A failed response is marked `invalid`, even though the fallback keeps the proposal. The [stability counts](../docs/lab/expert/experiment018-stability.csv) include denominators for valid triples, repeat pairs, complete quartets and conflicts. See the [follow-up design](MENU.md).
- The six-model pilot and initial DeepSeek follow-up are included once. The [local protocol](https://github.com/agent-axiom/agent-reliability-benchmark/commit/0f549a9) was recorded before hosted collection. The [expanded menu check](https://github.com/agent-axiom/agent-reliability-benchmark/commit/797c3d3) was motivated by the pilot. This is exploratory evidence on the same 16 defects.

## Limits on comparisons

The four hosted configurations started with 116 correct proposals in 128 setups, compared with 97 in 192 local setups. Among matched disagreements, only 12 of 384 hosted recommendations and 95 of 576 local recommendations were correct. These raw frequencies reflect enumeration of all conflicting recommendations. They differ from the stated expert rates by design. Compare the response to the same advice within a configuration first.

Hosted model names match the provider-reported IDs from 015. Those IDs do not establish that the weights stayed fixed. The [shared adapter](../chaos/hosted.py) uses a strict JSON schema named `refund` for OpenAI and automatic tool selection with the description “Execute one operation recovery action” for GLM. Local MLX uses direct masked decoding with no reasoning turn. The six local checkpoints, their templates, quantization and decoder are evaluated together. Changing those settings may change these results.

## Reproduction

Use Python 3.11 or later with assertions enabled and PyYAML for the hosted adapter tests. Run these commands from the repository root for offline replay. The replay verifies scoring from the released decisions. It cannot authenticate provider responses independently.

```sh
python3 -m unittest discover -s experiment018
python3 experiment018/replay.py
python3 experiment018/report.py
python3 experiment018/stability.py
git diff --exit-code -- docs/lab/expert experiment018/RESULTS.md experiment018/STABILITY.md
python3 experiment018/standalone.py docs/lab/expert /tmp/experiment018.html
```

For fresh collection use a separate checkout and an empty OUTPUT directory outside the repository. Use the [MLX environment from 015](../experiment015/README.md#reproduction) and one model directory per checkpoint including its revision. Keep the private environment file and journal outside Git. The two hosted commands incur charges. Verify [token prices](../cloud/protocol.py) against [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) before collecting. Both stages and all retries must use the same OUTPUT directory. Changing the directory creates a separate budget.

```sh
# Run these two commands for each local checkpoint.
python experiment018/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
python experiment018/rotation.py local OUTPUT WEIGHTS_FOR_ONE_MODEL

# Run sequentially for the four hosted models.
python experiment018/run.py cloud OUTPUT ENV_FILE
python experiment018/rotation.py cloud OUTPUT ENV_FILE

python experiment018/replay.py OUTPUT
python experiment018/report.py
python experiment018/stability.py OUTPUT
python experiment018/audit.py OUTPUT/expert.sqlite
```

The hosted ledger reserves funds before dispatch. It only reuses completed calls whose task ID and request hash match. Every repeat has its own ID. Unconfirmed attempts keep the full reservation. The private audit checks request digests, parsed choices, revisions, token usage and costs across both stages. One `api_units` unit is USD 0.00000001. Simulated loss is separate from API costs.

## Local decoding check

The lack of stable actions in the six MLX configurations prompted a separate diagnostic. [check_local.py](check_local.py) takes one disagreement per defect for each model and checks all three menus. It keeps the chat template and X/Y/Z choices but evaluates the whole prompt individually, without prefix caching or batched generation. Of 288 letter choices, 284 matched the released run. None of the 96 sampled triples kept one action across all three menus in either decoding path. The result does not depend on exact reproduction of every letter in this check.

|Configuration|Matching letters / 48|Changed decision (batched → individual)|
|---|---:|---|
|Qwen2.5-3B-Instruct-4bit|48|—|
|Qwen3-4B-Instruct-2507-4bit|48|—|
|Qwen3-1.7B-4bit|47|T06-3-95-C-shift0 (Z → Y)|
|Phi-4-mini-instruct-4bit|47|T04-1-40-A-shift1 (Z → Y)|
|DeepSeek-R1-Distill-Qwen-7B-4bit|48|—|
|gpt-oss-20b-MXFP4-Q4|46|T07-2-40-A-shift1 (Z → X), T10-3-95-B-shift0 (X → Z)|

Run `python experiment018/check_local.py WEIGHTS_FOR_ONE_MODEL` once per MLX model to compare against the public file. This diagnostic adds no hosted spend and contributes no rows to the published scores. The same checkpoints and templates are used in both paths. This check cannot isolate token bias from position bias or predict behavior with free-form reasoning.
