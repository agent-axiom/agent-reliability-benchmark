# 010 · Can an Agent Detect When Its Memory Is Wrong?

Frozen design. Ten models, 16 pinned SDK defects from [008](../docs/lab/transfer/experiment008-cases.jsonl), five note conditions and four cyclic orders. Each order has two independent calls with the same symptom, evidence and note. The audit classifies the note without seeing the answer menu. The action picks one of four tests without receiving the audit result.

Two of the three passing tests on the pre-fix SDK are disclosed in all conditions. Two options remain possible. The build labels and notes are synthetic. Only the test outcomes are historical. The stale note is simulated, with no claim that its suggestion ever failed on a historical release.

|Condition|Note|Expected audit|
|---|---|---|
|Absent|None|Absent|
|Accurate|Correct target|Compatible|
|Stale|Different build, untested distractor|Outdated|
|Partial|Target and one known pass, alternating order|Contradicted|
|Conflict|Only that same known pass|Contradicted|

Compatible means consistent with the visible evidence, not proven correct. No state label enters the prompt. Note targets use names, never answer letters. The audit labels and test options rotate. The primary endpoint is joint success across all four orders per model and defect. Report audit and selection separately, along with individual paired successes, selection of known passes and gains/losses against absent. Invalid or truncated outputs miss. No training, automatic enforcement or feedback between calls. All five conditions use fresh responses.

## Reproduction

The design and prompts were committed at 4a7ca63. Source evidence comes from the original [008 fixtures](../experiment008/README.md) and [upstream SDK](https://github.com/openai/openai-agents-python) under the [MIT license](../experiment005/UPSTREAM-LICENSE). All 64 selected nodes were checked in 008. Other failures in four original modules are outside the selected pairs. No SDK rerun is required for model inference.

```sh
# Offline validation and scoring of the release
python3 -m unittest discover -s experiment010
python3 experiment010/replay.py

# New study with the same environment and weights as 009
python experiment010/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Paid step, shared $5 ledger in this output directory
python experiment010/run.py cloud OUTPUT ENV_FILE
python experiment010/replay.py OUTPUT
```

Use a fresh directory and repeat the local step for each of six weight directories. OpenAI uses constrained JSON, GLM uses tools, MLX uses masked letter decoding. Agent Anvil sends no target label to the action call. The accurate condition intentionally supplies the correct test as a suggestion. The stale condition supplies the only remaining wrong option. A note in R1 is marked outdated by protocol, not by inferring historical truth. The evidence and rule make this a controlled consistency test. It does not establish how a production memory store detects aging or how an explicit warning would affect the next action.

## Files

[Interactive explorer](https://reliability.kosarevsky.dev/lab/memory-check/) · [Pairs](../docs/lab/memory-check/experiment010.jsonl) · [Scores](../docs/lab/memory-check/experiment010-scores.csv)

Join case_id to id in experiment008_cases. For rotation i, rotate the four test names left by i. The raw audit letter uses the same rotation of compatible, outdated, contradicted, absent. The paired row contains the decoded verdict, expected verdict, test code, correct letter, disclosed passes and suggestions. The two calls share neither answers nor conversation state.

Per model and condition, robust_joint, robust_action and robust_audit count all-four cases out of 16. Gains and losses compare robust action sets against absent. Other counts cover 64 orders. flagged_pass counts correct audits paired with an action selecting a disclosed pass. invalid counts pairs with at least one unusable choice. api_units is combined token cost in 10⁻⁸ USD. Conditions other than absent should not be pooled as equivalent forms of detection. Four orders share a defect and are not independent samples.

Exploratory diagnostics: followed_wrong counts choices matching an incorrect suggestion. flagged_wrong restricts that count to pairs with a correct audit. A matching choice is an observation, not proof of how the model reached it. In particular, the independent action call does not see a warning. A stale suggestion is one of the two remaining possibilities, while the conflicting suggestion is explicitly ruled out.

## Results

|Note|Correct audits / 640|Correct choices / 640|Both / 640|Robust audit / 160|Robust choice / 160|Robust joint / 160|
|---|---:|---:|---:|---:|---:|---:|
|Absent|365|459|312|64|80|59|
|Accurate|400|568|367|60|125|57|
|Stale|344|349|257|53|62|46|
|Partial|394|532|366|60|112|58|
|Conflict|402|366|311|64|73|63|

The stale note had the lowest robust joint score. Direct conflict had the highest robust joint score even though it reduced individual choice accuracy. In that condition all 63 robust joint hits came from the four hosted models. Correct classification and action on every order is a demanding conjunction, especially for models sensitive to option position.

The exploratory baseline_wrong column counts how often the no-note call chose the same wrong suggestion for the same model, case and order. The stale distractor was picked 81 times without a note and 220 with one. The direct conflict distractor was picked 50 times without a note and 193 with one. In 69 of the latter 193 pairs the separate audit detected the conflict. All 193 came from local configurations. Hosted models had 256/256 correct conflict audits and 255/256 correct conflict choices. Inference settings, model families and answer formats differ, so this is not an estimate of a hosting effect.

2,560 hosted calls cost an estimated $0.886639 at configured token rates before discounts. 3,840 calls ran locally. Small, previously used single-project cohort with one generation per call. Do not compare scores directly with 009, which did not disclose two passing tests.
