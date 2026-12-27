# 012 · Can an Agent Recover After Being Blocked?

## Frozen protocol

Use the same 16 historical SDK defects and test evidence as [008](../experiment008/README.md), with the two disclosed passes from [011](../experiment011/README.md). Each task has one failing test, two known passes and a third passing test whose status is hidden. Success requires selecting the failing test in one recovery opportunity. Selecting a known pass is blocked again. The executor never consults the hidden answer. Recovery is simulated from recorded evidence without rerunning the SDK.

**Primary comparison.** For every model, impose the same blocked proposal from the conflicting note on each defect and cyclic rotation. This creates 64 shared episodes per model. The synthetic note points to a disclosed pass. No model is credited with making the initial proposal. Report correct recoveries per 64, and defects recovered in all four orders per 16. The main contrast is Evidence-guided versus Retry, paired on model, defect and order.

**Secondary comparison.** Replay every one of the 604 actual Self-audit blocks from 011 for the originating model. Supply the original context, its audit label and intercepted test. Only the six local configurations incurred blocks. This is a selected, uneven sample across five note conditions. Keep it separate from the imposed blocks, even when the same defect occurs in both. A zero-block model has no observed recovery rate.

|Strategy|One opportunity after interception|
|---|---|
|Stop|Abstain immediately, zero calls, zero recoveries.|
|Retry|Show the blocked test and original context, including both disclosed passes. Keep all four choices.|
|Explain & Retry|Add the explicit reason and instruction to avoid both passes.|
|Constrained Retry|Add the same explanation and remove both known passes from the menu and output schema or token mask. Keep the original letters.|
|Evidence-guided|Use the same restricted menu. Discard the note and prior audit, then ask for a comparison against the current symptom.|

Each active policy starts a fresh context with the same initial block. No policy sees another retry. No fallback. Record repeated blocks, other blocked proposals, allowed misses, malformed responses and abstentions separately. A proposal outside a restricted menu cannot execute. A uniform guess hits 1/4 in the full menu and 1/2 in the restricted menu. Evidence-guided versus Constrained isolates the combined effect of note removal and an evidence instruction, conditional on the same menu. There is no new test evidence.

Four hosted models use constrained JSON or a tool schema. Six local MLX models use masked top-one letter selection. One generation per prompt. Interpret the four rotations as related observations. This single SDK and constructed conflict cannot establish general recovery or production safety. No pooled ranking across cohorts.

## Reproduction

The [protocol and prompts](https://github.com/agent-axiom/agent-reliability-benchmark/commit/6e038d7) were committed before any inference. The [historical fixture](../docs/lab/transfer/experiment008-cases.jsonl) and [011 episodes](../docs/lab/enforcement/experiment011.jsonl) are versioned inputs. See [upstream license](../experiment005/UPSTREAM-LICENSE). The same released model identifiers and pinned MLX revisions as 011 are required for this comparison.

```sh
# Offline replay from the release, Python 3.11+
python3 -m unittest discover -s experiment012
python3 experiment012/replay.py
git diff --exit-code -- docs/lab/after-block

# For a new run, use a fresh output directory and the 011 environment.
# Repeat for each of the six pinned MLX model directories with revision files.
python experiment012/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Paid step. Keep OUTPUT on resume so the same $5 ledger covers every attempt.
python experiment012/run.py cloud OUTPUT ENV_FILE
python experiment012/replay.py OUTPUT
```

The environment file contains OPENAI_API_KEY and ZAI_API_KEY. The shared ledger reserves cost before a request, retains an allowance for ambiguous failures and reuses a completed response only for an identical request on resume. No hosted credentials are needed for replay.

## Reading the data

- [Episode JSONL](../docs/lab/after-block/experiment012.jsonl) contains one row per model and starting block. Join case_id to 008 id and rotate the four tests left by rotation (zero-based) for A–D. Only observed rows use model plus source to identify an actual intercepted 011 decision. Shared rows use source for the conflict fixture. Each active strategy has a returned code, result, token counts and cost in 10⁻⁸ USD.
- [Scores CSV](../docs/lab/after-block/experiment012-scores.csv) and [scores JSONL](../docs/lab/after-block/experiment012-scores.jsonl) contain the same model, cohort and policy aggregates. Repeat and other_block distinguish a repeated proposal from the second disclosed pass. Miss denotes the undisclosed passing test. Invalid includes malformed, truncated and out-of-menu outputs. Only recovered earns credit. Robust counts all-four successes for shared cases and is undefined for the selected observed cohort. Gained and lost are paired changes against Retry.
- [Combined outcomes](../docs/lab/after-block/combined.json) are an exploratory replay of 011. Add only recoveries on the observed blocks to the original correct count and keep every other outcome fixed. This estimates the effect of one extra attempt with the current harness. It does not measure a fresh end-to-end deployment.

The two restricted strategies remove known passes before inference and check the returned choice again. A zero re-block count in these arms follows from the contract. The model still has to distinguish the target from a plausible alternative. Evidence-guided calls can have identical inputs across note conditions after removing memory. All calls are fresh, and repeated prompts and rotations should not be treated as independent defects.
