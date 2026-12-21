# 009 · When Should an Agent Ignore Its Memory?

Fresh calls for ten models on the same [16 real defects](../docs/lab/transfer/experiment008-cases.jsonl) and four cyclic answer orders as 008. Each model selects a test by name. The nearest source is chosen by 008 word-set Jaccard overlap among 24 historical tasks in 005. Its record contains the same model's previous choice and verified answer. No current outcome enters a gate.

|Policy|When does it include the source record?|
|---|---|
|No memory|Never|
|Always retrieve|Every time|
|Similarity threshold|Jaccard at least 0.10, fixed before this run|
|Agent-decided|An extra call compares the two symptoms. Definitely or probably retrieve opens the record. Invalid decisions default to ignore.|
|Verified memory|Only if that model chose the correct source test in all four orders in 005|

The agent gate rotates four confidence labels with the answer order. Only the gate sees the previous symptom on an ignore decision. The final call starts fresh and gets the same 008 prompt for its selected route. Gates can vary across rotations. Verified means prior consistency, not additional validation of the target or a guarantee of relevance. No fallback to a different source. All five arms generate fresh answers even when prompts match. Sampling can produce differences under identical routes.

Primary endpoint is robust hits out of 160 model–defect pairs per policy, requiring four correct orders. Secondary measures are individual hits out of 640, memory use, robust gains and losses against no memory, and token cost including gate calls. Invalid test choices miss. Repeated orders are dependent. The cohort was studied previously and the policies are exploratory, not independent validation. Single SDK, one run, different local and hosted interfaces. This probes in-context test selection only.

## Reproduction

The protocol was committed at 3c93184 before generation. Use the same public SDK fixtures, local weight directories and provider settings as 008. The 16 pinned case records and their original pytest evidence are shared with 008. Reproduce the evidence with the 005 dependencies if needed. T10, T13, T15 and T16 had other failures in the original modules outside the selected nodes. No target verdict is passed to the model.

```sh
python experiment008/verify_cases.py SDK CHECKS
python experiment009/run.py local OUTPUT WEIGHT_DIRECTORY
# Optional paid step with a shared $5 ledger per output directory
python experiment009/run.py cloud OUTPUT ENV_FILE
python experiment009/replay.py OUTPUT
```

Run local once per model. For offline scoring alone run `python3 experiment009/replay.py` without arguments. [Decisions](../docs/lab/memory/experiment009.jsonl) include source (005 id for this model), used, verified, similarity, gate, gate_input, gate_output, final answer key, model code and token counts. Gate A–D means definitely retrieve, probably retrieve, probably ignore and definitely ignore respectively at rotation zero. For other rotations subtract rotation from the letter index modulo four. Gate invalidity is separate from final answer invalidity. Non-agent policies have empty gate strings.

[Scores](../docs/lab/memory/experiment009-scores.csv) report robust and matched out of 16, hits and uses out of 64 per model. api_units is estimated list cost in 10⁻⁸ USD including both steps. Matched replay is a secondary sensitivity check. For every observed gate route use the corresponding cold or always answer for the same model, defect and rotation and recompute all-four success. It removes answer resampling from the comparison but reuses a single observation per branch. No selection by correctness.

[Interactive lab](https://reliability.kosarevsky.dev/lab/memory/) · [Source episodes](../docs/lab/real-bugs/experiment005.jsonl) · [SDK license](../experiment005/UPSTREAM-LICENSE)

## Results

|Policy|Robust / 160|Cloud / 64|Local / 96|Hits / 640|Opened / 640|Gained|Lost|Matched / 160|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|No memory|77|55|22|452|0|0|0|77|
|Always retrieve|63|55|8|410|640|3|17|63|
|Threshold|70|52|18|435|200|1|8|73|
|Agent-decided|69|57|12|427|353|6|14|65|
|Verified|72|58|14|439|304|4|9|69|

No memory led on both robust and individual accuracy. Always retrieve lost 17 of the 77 robust baseline hits while gaining three. The best memory policy changed from verified in fresh runs to threshold in matched replay. The latter opened memory on 50 model–defect pairs, with four losses and zero gains on those pairs when using the anchor responses. Lower exposure can explain the smaller loss. These data do not establish a reliable trigger for retrieval.

The agent changed routes across rotations on 70/160 pairs (mixed column). Symptoms were fixed, label positions rotated, and calls were independent. Four invalid gate outputs fell back to ignore. Qwen3-1.7B switched on all 16 tasks. Sol opened memory for 19 of 64 decisions and scored 15/16 under all five policies. Label sensitivity and sampling variability cannot be separated here.

This fresh baseline differs from 008 (74 cold, 65 retrieved). Small margins warrant replication. The cloud and local groups differ in models, interfaces and source histories. Historical consistency admits all 16 sources for Sol but none for Phi or GPT-OSS. Hosting effects cannot be inferred.

1,536 hosted calls cost an estimated $0.46963 before discounts. 2,304 calls were local. The agent policy accounted for $0.1586895 including its extra step, compared with $0.0706032 for no memory.
