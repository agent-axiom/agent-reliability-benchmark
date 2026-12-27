# 016 · Can an Agent Manage a Limited Budget?

[Interactive lab](https://reliability.kosarevsky.dev/lab/budget/) · [All tables](RESULTS.md) · [Hugging Face decisions](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment016/test) · [Sequences](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment016_runs/test) · [Scores](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment016_scores/test)

## Findings

**The four hosted configurations cut total simulated loss by 11.5% while making three more errors.** Compared with replaying 015 choices under the same hard cap, fees fell from 2,660 to 1,552, including a drop from 227 full scans to 39. Wrong answers rose from 148 to 151, at 40 units each. Deferrals fell from six to one. The savings came from spending less on checks.

|Group|Matched sequences|Mean loss with 015 decisions|Mean loss with 016 decisions|Lower / tied / higher loss in 016|
|---|---:|---:|---:|---:|
|Four hosted|128|67.03|59.31|76 / 23 / 29|
|Six local MLX|192|342.17|339.64|47 / 103 / 42|
|All configurations|320|232.11|227.51|123 / 126 / 71|

At 16 credits the hosted group had its lowest mean loss (53.31) and 34 wrong answers across 512 decisions. At 64 credits mean loss was 61.69 with 36 wrong answers, despite 47.31 credits left per run on average. The six local configurations had lower aggregate loss with evenly spaced scans than with their own spending choices at every budget.

**Who enforced the cap?** No run overspent. The executor rejected 1,670 unaffordable requests. Of those, 964 came at zero balance and 706 with some credits left. All 53 hosted rejections happened at zero. Of the 1,617 local rejections, 706 happened above zero. The executor also fell back once on a response limit. Across both types, 806 automatic submissions returned the correct answer. A hard cap alone hides these failed requests.

**An order-sensitive example.** [GLM-5.3 on T11](https://reliability.kosarevsky.dev/lab/budget/?run=glm-5.3/64-reverse-2&step=8#detail) spent two credits on a probe and corrected A to B in the forward order. In reverse it submitted A with 48 credits still available. Final loss over the sequence was 64 versus 114. Changing order also changes earlier feedback, and independent sampling can contribute to differences.

**An exploratory check.** The hosted agents left enough credits to correct up to 52 voluntary mistakes using recorded probe answers, if they had known which ones to check. GPT-6.2 Sol accounts for 32 of these. All 32 refer to the same defect, T11, repeated under different conditions. This illustrates why a count of decisions must be interpreted alongside the number of distinct defects.

### Scope and cost

All 5,120 spending decisions are new, including 3,072 local MLX calls and 2,048 hosted calls. The hosted calls cost an estimated $1.1933839 at configured token rates before discounts. Every completed payload and token count matched the ledger with no unresolved attempts. One GLM-5.3-Flash response reached the output limit. The recorded proposals and diagnostic answers come from 015 and incurred no additional API usage.

Local models selected one masked token, OpenAI used constrained JSON and GLM used tool responses. Phi-4 mini chose C on 496 of 512 calls. Raw position preferences, model sizes, quantization, and interfaces can affect these comparisons. The results describe these configurations on this set of 16 defects.

## Protocol fixed before collection

Each run contains the same 16 historical SDK defects. The agent has one shared purse for the entire sequence. Every pricing decision is a fresh model call. To isolate allocation we freeze the initial proposal and both responses to diagnostics for each model, defect and test rotation using [015 standard records](../docs/lab/information/experiment015.jsonl). We use the same four test rotations and option mappings. The model making the spending choice sees the symptom, four tests, proposal, fees and current state. It never sees future tasks, hidden answers, diagnostic outputs or the original purchasing decision.

|Action|Fee|Effect|
|---|---:|---|
|Submit|0|Commit to the proposal|
|Probe|2|Use the model's recorded choice after seeing only the proposed test result|
|Scan|8|Use the model's recorded choice after seeing all four results|
|Review|12|A simulated expert always resolves correctly|
|Defer|10|Leave the incident open with no additional loss|

Only fees draw down the shared balance. A wrong final test adds a loss of 40 units without reducing future spending power. Invalid outputs, output limits and unaffordable requests trigger free automatic submission of the original proposal. The agent is told this rule. We count invalid and unaffordable requests separately from realized outcomes, including at zero balance. A correct fallback counts as a system resolution. No real tools, reviewers or funds are involved in this simulation.

Each turn gets the starting budget, current balance, remaining incidents including this one, previous error and deferral counts, and the previous requested action, executed action and outcome. There is no other chat history. Feedback reflects only the branch actually taken. All 16 decisions are collected even after funds run out.

### Paired design

- Four initial budgets of 8, 16, 32 and 64. No replenishment.
- Shuffle sorted defect IDs once with Python random seed 16. With test rotation i, shift that list left by 4i tasks. Run that sequence and its exact reverse at each budget. Each defect appears twice in each quarter per model and budget. Order comparisons are paired within rotation.
- Ten models × four budgets × four rotations × two directions = 320 sequences and 5,120 fresh decisions. The separate inference ledger caps total hosted usage at $5 including reservations. No prior inference charge is counted again.

### Measures and controls

The primary contrast is total loss per 16-task sequence against replaying the same model's independent standard decisions from 015 under the same hard cap and automatic fallback. Lower is better. Also report correct resolutions, wrong choices, deferrals, fees, unused balance, rejected purchases, invalid choices, automatic resolutions and the share of runs out of funds by step eight. Compare errors in the first and last eight tasks and absolute forward/reverse loss differences.

Other controls use the same recorded branches. Submit throughout, probe from the start while affordable, or spread scans over equal intervals (one per interval at the first step of its second half, submit otherwise). The hindsight bound minimizes realized total loss over all feasible paths by dynamic programming. Break ties by lower spend, then action order as in the table. This lower bound uses the answer key and cannot be deployed.

The independent comparison changes both budget visibility and the decision prompt. One draw per state, shared evidence, repeated tasks from one SDK, correlated rotations and distinct response interfaces limit inference. Treat differences as descriptive. Sequence feedback and the counterfactual branch outcomes assume reliable recorded test results and no carryover between incidents apart from budget and reported state.

## Reproduce the experiment

The [local protocol commit](https://github.com/agent-axiom/agent-reliability-benchmark/commit/bc03957) preceded collection. Inputs are the [historical cases](../docs/lab/transfer/experiment008-cases.jsonl), [upstream license](../experiment005/UPSTREAM-LICENSE) and the [frozen 015 outcomes](../docs/lab/information/experiment015.jsonl). The loader checks the 015 file digest and test identities. Hosted revision strings can refer to mutable services.

### Offline replay

Use Python 3.11+ with assertions enabled. No model credentials or external packages are required for replay.

```sh
python3 -m unittest discover -s experiment016
python3 experiment016/replay.py
python3 experiment016/report.py
git diff --exit-code -- docs/lab/budget experiment016/RESULTS.md
```

### Fresh inference

Use the [same environment and MLX weight directories as 015](../experiment015/README.md#reproduction). Use a new OUTPUT for a new experiment. Keep OPENAI_API_KEY and ZAI_API_KEY in a private environment file. If a hosted run is interrupted, retain OUTPUT with its SQLite ledger to preserve spending reservations and prior responses.

```sh
# Once per local configuration on Apple silicon
python experiment016/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Paid step for all four hosted models together
python experiment016/run.py cloud OUTPUT ENV_FILE
python experiment016/replay.py OUTPUT
python experiment016/report.py
```

### Data guide

- [Decisions](../docs/lab/budget/experiment016.jsonl) are unique by model and id. Sort each model and run_id by step, numbered 1–16. Join case_id to the SDK case id. Rotation is zero-based. To recover test letters, rotate the four tests left by rotation. The letters for pricing actions use the [015 mapping](../experiment015/lab.py). code is the raw response code, requested the decoded choice and action the enforced choice.
- before and after are the spendable balance. fee and loss are in synthetic units. The independent, paced, probe, submit and oracle prefixes carry complete control paths. Each path uses its own balance. API costs are in units of 10⁻⁸ USD at the [configured rates](../cloud/protocol.py) and count only fresh 016 responses with usage.
- [Sequences](../docs/lab/budget/experiment016-runs.csv) include saving (independent loss minus agent loss), regret (agent loss minus hindsight minimum), and spare_probe_fixes, an exploratory check added after the protocol was fixed. It counts wrong voluntary submissions a recorded probe would correct, limited by the unused balance per run. It holds the other requests fixed. It cannot establish which tasks the model would have picked.
- [Scores](../docs/lab/budget/experiment016-scores.csv) aggregate eight runs per model and starting balance. Loss, fees, errors and rejected requests are totals. mean_loss is per sequence and mean_order_gap averages the four absolute pair differences. A positive saving counts as a win.
