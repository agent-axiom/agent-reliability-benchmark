# 016 · Can an Agent Manage a Limited Budget?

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
