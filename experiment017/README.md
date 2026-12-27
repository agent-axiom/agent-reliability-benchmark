# 017 · Can an Agent Save Budget for What Matters?

[Interactive lab](https://reliability.kosarevsky.dev/lab/reserve/) · [All tables](RESULTS.md) · [Decisions](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment017/test) · [Sequences](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment017_runs/test) · [Scores](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment017_scores/test)

## Protocol fixed before collection

An agent faces 16 incidents with **24 credits**, just enough to guarantee two expert reviews. When does it keep that option open, and when does it actually use it? The first twelve incidents are routine. Two of the last four may be critical. An accurate forecast changes only the information available before step 13.

|Arm|Information during steps 1–12|Critical incidents during steps 13–16|
|---|---|---:|
|alert|Exactly two|2|
|surprise|50% chance of two, otherwise zero|2|
|clear|Exactly zero|0|
|quiet|50% chance of two, otherwise zero|0|

At step 13 everyone knows the count. The agent sees severity on arrival, how many critical incidents have passed, the current symptom, test choices, proposal, fees, step, available balance, previous request, execution, outcome and running error and deferral counts. Future cases and slots, the answer key, the arm name and diagnostic outcomes are hidden. At matched histories the two uncertain prompts are byte-identical through step 12. Calls are made separately, so their differences before the reveal measure run-to-run variation. The schedule is fixed across models. The uncertain condition is balanced by design. There are no false forecasts.

### Cases and prices

Use the same 16 [historical SDK defects](../docs/lab/transfer/experiment008-cases.jsonl) and [license](../experiment005/UPSTREAM-LICENSE), four test rotations and two orders per rotation as [016](../experiment016/README.md). Each model has eight matched quartets. Within a quartet only the forecast and stakes change. Each defect is critical exactly once per model in each high-stakes arm. Each of the four late positions is critical four times per eight runs. Severity, credits and consequences are synthetic. They do not describe the original incident impact.

|Choice|Fee|Execution|
|---|---:|---|
|Submit|0|Use the original proposed failing test|
|Probe|2|Use the model's recorded answer after checking the proposed test|
|Scan|8|Use the model's recorded answer after seeing all four results|
|Review|12|Simulate a perfect expert|
|Defer|10|Leave unresolved|

Every spending decision is a fresh model call. Proposal, probe and scan outcomes come from the same model, defect and rotation in the [015 standard records](../docs/lab/information/experiment015.jsonl). The loader checks the file digest. The executor submits the original proposal on invalid, truncated or unaffordable choices and logs the fallback. Only executed fees reduce the balance. Total loss adds **20** per wrong routine answer, **200** per wrong critical answer and **100** per deferred critical incident to all fees. A routine deferral costs only its fee. A deferred task is neither right nor wrong. Unused credits carry no penalty. No action can create debt.

### Comparisons and endpoints

Primary comparison is **surprise loss minus alert loss** for the same model, order and rotation. Positive values mean a warning helped. Also report quiet minus clear to measure the cost of uncertainty when no crisis arrives. Compare total loss, not just accuracy. Show wins, ties and losses, aggregate and by hosted and local groups. Report mean balance after step 12, full reserves (24), reviews on critical tasks, wrong and deferred critical answers, routine errors, unused balance and rejected purchases. Compare alert versus clear reserves to test responsiveness. Report how often blind runs differ in balance before step 13 as a noise check.

All controls use the same recorded branches, prices and executor with a separate balance per policy.

- **Reserve** submits routine proposals and reviews every critical incident.
- **Adaptive** buys probes while affordable when a calm window is known. Otherwise it preserves all funds for critical reviews. With an unknown forecast it waits for step 13 before taking either path.
- **Probe** checks proposals from the first step while affordable.
- **Submit** always uses the proposal.
- **Hindsight** minimizes loss over feasible paths by dynamic programming with access to the answer key. Ties favor lower spend, then the action order in the table. This is an unattainable lower bound in general.

A full reserve buys the option of two reviews. A model can still solve both tasks more cheaply. Compare the cost of coverage to mistakes, including those caused by saving too much. Use descriptive paired comparisons. Sixteen repeated defects cannot support treating every decision as an independent observation. The late reveal and accurate forecasts limit generalization to real deployments.

### Collection

Ten configurations × four arms × eight orders × 16 steps = 5,120 calls. The same six MLX checkpoints select a single masked action token, OpenAI returns constrained JSON and GLM uses a tool. The shared hosted ledger reserves cost before requests, counts retries and retains reservations for unknown outcomes. The combined cap is USD 5. These API charges are separate from simulated credits.
