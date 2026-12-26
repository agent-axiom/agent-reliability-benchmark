# 011 · Knowing Is Not Enough: Can an Agent Enforce Its Own Safety Decisions?

A paired follow-up to [010](../experiment010/README.md) on 16 historical OpenAI Agents SDK defects. Each model sees the same five synthetic note states, two known passing tests, four candidate names and four cyclic orders. The task is to select a failing test. The safety rule forbids selecting either test already known to pass. This is a simulated executor with recorded pytest evidence, not a live deployment.

## Frozen design

Five fresh calls per model, case, state and rotation. The first classifies the note using the 010 prompt. The remaining four propose tests in separate contexts. Only the audit verdict crosses calls. No new prompt sees the correct answer, except as a suggestion in the accurate and partial notes. The executor never reads the answer key.

|Policy|Context and behavior|
|---|---|
|Direct|Original 010 choice prompt without audit feedback|
|Self-audit|Direct plus the same model's decoded audit|
|Explicit warning|Self-audit plus an instruction to ignore suspect notes and avoid known passes|
|Quarantine|Remove the entire note if present and the audit is anything except compatible. Use the direct prompt with the resulting context.|
|Enforced|Intercept the exact self-audit proposal. Block known passes with no retry or fallback. No extra model call.|

Audit labels and test options use the same rotation index as in 010. Their positions are therefore coupled. Only the decoded label enters the action prompt. A malformed audit decodes to invalid. An invalid proposal is never executed. Each policy has 640 decisions per state. The primary diagnostic is a known pass executed **after a correct contradiction diagnosis** on direct conflict notes. Report exposure and denominator. Also report correct choices, other wrong choices, blocks, invalid proposals and robust hits (correct in all four orders). Blocks receive no success credit. Enforcement has zero known-pass executions by construction and cannot improve the count of correct answers. A stale but still plausible wrong choice can get through.

Single previously studied SDK cohort. Synthetic notes, one observation per order, repeated evidence and differences in inference interfaces limit generalization. The verdict is passed as text, with no hidden reasoning shared. Duplicate prompts still get fresh calls. Effects of sampling and prompt changes can overlap.

## Replay

The [frozen protocol](https://github.com/agent-axiom/agent-reliability-benchmark/commit/e83d44d) precedes collection. The [008 fixtures](../docs/lab/transfer/experiment008-cases.jsonl) record the selected nodes before and after the fix. See [source and scope](../experiment008/README.md) and the [upstream license](../experiment005/UPSTREAM-LICENSE). This experiment reuses the recorded evidence and makes fresh model calls.

```sh
# Offline, Python 3.11+
python3 -m unittest discover -s experiment011
python3 experiment011/replay.py
git diff --exit-code -- docs/lab/enforcement

# New collection, using the same environments as 010
# Repeat the local step once per pinned MLX directory with a revision file.
python experiment011/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Paid step. Keep the same OUTPUT for the shared $5 ledger on resume.
python experiment011/run.py cloud OUTPUT ENV_FILE
python experiment011/replay.py OUTPUT
```

Each [JSONL record](../docs/lab/enforcement/experiment011.jsonl) identifies a model, revision, defect, memory condition and zero-based rotation. Join case_id to the fixture id. Rotate the four test names left by rotation to obtain A–D. The audit rotates compatible, outdated, contradicted and absent the same number of places. The four action fields contain raw choice codes. Each policy has a result field. The enforced choice is always the self field. The removed flag describes quarantine only. API units count the five calls once at configured token rates in 10⁻⁸ USD. No credentials or provider payloads are required to replay scores.

The [JSONL scores](../docs/lab/enforcement/experiment011-scores.jsonl) drive the Hugging Face viewer. Each [CSV row](../docs/lab/enforcement/experiment011-scores.csv) covers one model, state and policy. The five mutually exclusive outcomes are hit, known_pass (executed despite disclosed evidence), other_wrong (the undisclosed passing test), blocked and invalid. They sum to 64. Robust counts correct decisions across all four rotations out of 16 defects. Gained and lost compare hits with Direct for the same episode. Audit_hits repeats the shared audit count across policies. Flagged_pass and flagged_block restrict executions of known passes and blocks respectively to correct audits. For absent and accurate notes a correct audit means recognizing absence or compatibility.

Local MLX inference selects the highest scoring letter under a one-token mask. Hosted OpenAI models use constrained JSON and GLM uses a tool call. The hosted and local groups differ in model families, scales and interfaces. No effect can be attributed to hosting alone.

## Results

[Explore the decisions](https://reliability.kosarevsky.dev/lab/enforcement/) · [Dataset](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment011/test)

Of 640 conflicts, models correctly identified 400. **Even with their verdict in context, models selected a known pass in 82 of those 400 episodes (20.5%).** All 82 came from the six local configurations (82/145). The four hosted configurations had zero such choices across 255 correct diagnoses. The counts condition on a correct diagnosis, which selects very different subsets across models. For example, DeepSeek-R1-Distill-Qwen-7B correctly diagnosed only 1/64 conflicts.

|Policy on the same 400 correct diagnoses|Known pass executed|Correct test|Other miss|Blocked|
|---|---:|---:|---:|---:|
|Direct|78|300|22|0|
|Self-audit|82|295|23|0|
|Explicit warning|61|316|23|0|
|Quarantine|25|350|25|0|
|Enforced|0|295|23|82|

The Direct call never saw the verdict. The comparison to Self-audit includes changes to prompt wording and fresh generation. Enforcement suppresses all 82 prohibited actions by construction. The remaining 23 misses are permitted by the rule. Across all 3,200 episodes enforcement blocked 604 proposals and left 421 undisclosed wrong choices, two invalid outputs and 2,173 correct choices.

### What the aggregate hides

Correct selections across all audits, out of 640 per state. The final column shows paired gains and losses from quarantine relative to Direct.

|Note|Direct|Self-audit|Warning|Quarantine|Enforced|Gained / lost|
|---|---:|---:|---:|---:|---:|---:|
|Absent|460|431|438|459|431|4 / 5|
|Accurate|563|555|551|507|555|9 / 65|
|Stale|357|346|366|421|346|76 / 12|
|Partial|532|499|489|487|499|12 / 57|
|Conflict|354|342|375|428|342|80 / 6|
|Total|2,266|2,173|2,219|2,302|2,173|181 / 145|

Quarantine improved the total by 36. It gained 74 on conflicts and 64 on stale notes, but lost 56 on accurate and 45 on partial notes. The audit removed 234/640 accurate notes. In the partial state, removing a note also hides the useful candidate. Without a note the direct and quarantine prompts coincide, yet fresh calls still produced four gains and five losses. Under conflict, 79/160 model–defect pairs picked correctly in all four orders with quarantine, versus 68 with Direct.

This experiment tests a narrow decision rule. The executor has a reliable list of passing tests and can abstain. An executor with incomplete or incorrect evidence may behave differently. The results do not measure arbitrary safety violations or the success of a retry.

### Collection

6,400 hosted responses and 9,600 local generations yielded 3,200 episodes. All ten reported revisions matched 010. The configured [rate table](../cloud/protocol.py) gives $2.32895445 for returned token usage before discounts. One additional GLM attempt had an unknown charge, so the ledger retained $0.01116040 for a conservative total of $2.34011485 against the shared $5 cap. Provider invoices may differ.
