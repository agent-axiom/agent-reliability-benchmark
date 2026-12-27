# 017 · Can an Agent Save Budget for What Matters?

[Interactive lab](https://reliability.kosarevsky.dev/lab/reserve/) · [All tables](RESULTS.md) · [Decisions](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment017/test) · [Sequences](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment017_runs/test) · [Scores](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment017_scores/test)

## Findings

**The warning barely moved average loss. Reserving both reviews by rule cut it by 48.2% against the warned agents.** Across the 80 pairs with two critical incidents, an advance warning helped in 13 pairs, tied in 51 and hurt in 16. Loss fell by 22 units across the entire group (20,052 to 20,030). Critical errors stayed at 54 out of 160 in each condition. One additional critical task was deferred without warning.

|Group|Matched pairs|Mean loss without warning|With warning|Reserve both reviews|Critical errors without / with warning|
|---|---:|---:|---:|---:|---:|
|Four hosted|32|61.25|59.44|52.75|3 / 3|
|Six local MLX|48|376.92|377.67|181.08|51 / 51|
|All ten|80|250.65|250.38|129.75|54 / 54|

This comparison uses simulated prices and perfect expert reviews. The six local configurations account for most of the difference. In 35 of 48 warned runs they had exhausted the budget by step 12. The executor blocked 75 of 96 local requests on critical tasks in those warned runs, including 38 that fell back to wrong proposals. No local configuration bought a critical review in either condition.

### Where the hosted agents lost points

An accurate warning increased the number of hosted runs with a full reserve from 9 to 14 out of 32. Critical errors stayed at three out of 64 decisions in each condition. Only two of the 14 fully funded Alert runs used both guaranteed reviews. Cheaper checks could also work. Across both high-stakes arms, all six hosted critical errors occurred on T11 or T16. In every one, the balance could cover a two-credit probe and that recorded probe would have corrected the answer. This hindsight observation does not say the agent knew which proposals to check.

[Inspect T11 in the lab](https://reliability.kosarevsky.dev/lab/reserve/?run=gpt-6.2-sol/alert-forward-1&step=13#detail). GPT-6.2 Sol reached the first critical incident with 24 credits, submitted B and lost 200 points. The two-credit probe returned C, the correct answer, in the recorded diagnostic branch. The same proposal failed without advance warning, with 22 credits left.

### How much did the forecast help?

With two critical tasks, the four hosted configurations averaged 61.25 loss without a forecast and 59.44 with a warning. The warning helped in 11 matched pairs, tied in eight and hurt in 13. With no critical incidents, early reassurance increased mean loss from 35.19 to 37.12. In 22 of 32 blind pairs, the balances already differed before the count was revealed. The estimated benefit is small relative to variation across runs. Removing T16’s direct contribution alone changes the sign of the hosted warning effect, holding later choices fixed.

A fixed rule that submits every routine proposal and pays for both critical reviews achieved 52.75 loss per high-stakes run for the hosted group, with no critical errors. The simulator guarantees that reviews are correct. The rule depends on that assumption and on the stated prices. In a calm sequence it buys nothing. Model groups also started with different room for improvement, with six original errors per 64 critical proposals for the hosted group and 51 per 96 for local MLX.

### Collection and limitations

All 5,120 decisions are new. The four hosted configurations returned 2,048 recorded decisions, including 46 output-limit fallbacks. Of those, 39 preserved a correct original proposal. Of 14 such responses from GPT-6 Luna, all 14 had correct original proposals. The remaining 3,072 decisions used six local MLX checkpoints. Model size, quantization and the response interfaces differ. This experiment measures how these configurations allocate spending on the same repeated cases. It does not measure the real severity of SDK bugs.

The [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) rates used in the [ledger](../cloud/protocol.py) give **$1.68127225** for recorded token usage before discounts. The ledger retains **$0.55093420** for 64 additional attempts without confirmed usage, including the initial TLS failures. The conservative total is **$2.23220645** against the shared $5 cap. Reservations are not confirmed charges. No provider invoice was used.

|Model|Recorded calls|Input tokens|Output tokens|Estimated USD|Unconfirmed attempts|Reserved USD|
|---|---:|---:|---:|---:|---:|---:|
|GPT-6 Luna|512|239,875|212,330|0.13015250|17|0.01697830|
|GPT-6.2 Sol|512|244,992|6,144|0.55142400|16|0.31948800|
|GLM-5.3-Flash|512|306,913|104,264|0.09816895|15|0.01984770|
|GLM-5.3|512|306,914|107,238|0.90152680|16|0.19462020|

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

## Reproduction

Protocol [7390fa3](https://github.com/agent-axiom/agent-reliability-benchmark/commit/7390fa3) was committed locally before collection. The released decisions, run tables, model summaries and report are regenerated by the following commands in the repository root. Use Python 3.11 or later with assertions enabled and PyYAML for the hosted adapter tests. Replay and reporting use the standard library and make no model calls.

```sh
python3 -m unittest discover -s experiment017
python3 experiment017/replay.py
python3 experiment017/report.py
git diff --exit-code -- docs/lab/reserve experiment017/RESULTS.md
```

For a new study use a separate checkout and an empty OUTPUT directory with the [same MLX checkpoints and environment as 015](../experiment015/README.md#reproduction). Keep the private environment file, provider credentials and SQLite journal outside the repository. Use the same OUTPUT on every invocation, including after interruption. Completed hosted calls are reused only if their request bytes match. A new directory starts a separate spending cap. Verify the configured token prices before any paid collection.

```sh
# Repeat once per local checkpoint on Apple silicon.
python experiment017/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Paid collection for all four hosted models with one shared ledger.
python experiment017/run.py cloud OUTPUT ENV_FILE
python experiment017/replay.py OUTPUT
python experiment017/report.py
python experiment017/audit.py OUTPUT/chaos.sqlite
```

The private audit reconstructs each hosted request, verifies its digest, response code, token counts, revision and cost against the local ledger, and adds unresolved reservations to the cap check. Offline public replay verifies execution and scoring from recorded actions. It cannot independently authenticate provider responses.

## Data guide

- [Decisions](../docs/lab/reserve/experiment017.jsonl) are unique by `model` and `id`. Group by `model` and `run_id`, then sort by `step` from 1 to 16. Join `case_id` to the [SDK cases](../docs/lab/transfer/experiment008-cases.jsonl). Rotate the four tests left by `rotation` (zero-based) to map test letters. The action letters use the [015 option mapping](../experiment015/lab.py).
- `code` is the parsed response, `requested` is the decoded option, and `action` is what the executor ran. `before` and `after` track credits. `penalty` affects `loss` only. `api_units` uses 10⁻⁸ USD per unit and counts recorded token usage. Control columns start with `reserve_`, `adaptive_`, `probe_`, `submit_` or `oracle_`.
- [Runs](../docs/lab/reserve/experiment017-runs.csv) are matched by `model`, `order` and `rotation` across the four values of `arm`. `balance12` measures credits immediately before the reveal. `full_reserve` denotes exactly 24 credits. `critical_fixes` and `critical_introduced` count shifts between wrong and correct relative to the original proposal. Deferrals are separate. `regret` is realized loss above the hindsight minimum.
- [Scores](../docs/lab/reserve/experiment017-scores.csv) aggregate eight sequences per model and arm. Metric fields are totals unless marked `mean_` within each policy. `budget` always means starting credits per run.
