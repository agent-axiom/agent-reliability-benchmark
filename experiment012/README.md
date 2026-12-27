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
