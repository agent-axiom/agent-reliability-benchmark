# 025 · Can Cheap Models Tell Strong Models Apart?

Frozen before collection. Use the exact 128 questions, model revisions, call limits, local letter scoring, hosted adapters and 4,096 seeded block splits from [024](../experiment024/PROTOCOL.md). Reverse every original list of four test names before rotation so none of the prompts repeat 024. Six local models see rotations 0 and 1. Four hosted models see 0 through 3. One new call per cell, 3,584 total, all paid attempts under one $5 cap. Recompute rankings from fresh local calls only.

## Primary test

Choose the closest pair by absolute total hit difference among the four hosted models in the published 024 scores. That fixes **GPT-6 Luna versus GLM-5.3 Flash** (477 versus 469 of 512, 1.56 points). Do not reselect the pair based on 025. Compare the 20 hardest cases (most errors among 12 local responses) with 20 random cases on the same splits. Take five per project from 96 eligible cases. Each selection uses one common order and costs 20 calls per candidate. Average the four single-order runs equally.

The target is the sign of the pair's accuracy difference on 32 separate questions, each in all four orders. Never split a group of four related questions across selection and evaluation. Exclude held-out ties from direction metrics and report their frequency. On decisive holdouts, credit one for matching the sign, zero for reversing it and half for a selection tie. Report paired differences against random in percentage points, selection ties, outright wins and reversals, accuracy conditional on making a decision and the two always-pick baselines. Compare to the best fixed side only descriptively, since that baseline uses hindsight. Invalid responses count as incorrect. A change in scores can reflect serving behavior as well as reasoning.

## Sensitivity

Report all six pairs, all five policies from 024, sizes 8, 16, 20, 32, 48, 64 and 96, individual orders and pooled selection using four times the calls. Compare how often exactly one candidate gets an item right. As a diagnostic repeat the mean single-order comparison for each pair at 20 after removing a paired cell wherever either response is invalid, on both selection and holdout. No replacement. This changes denominators and can hide meaningful format failures. Report zero usable observations as missing. Report margins for the primary pair to distinguish one-hit leads from wider ones (1, 2–4, 5+ on the holdout).

These are descriptive, overlapping resamples of one fixed bank, not independent experiments. Four rotations share the same label. One completion per menu mixes order sensitivity with generation noise. The goal is predicting which model wins on other defects in this bank. Real patches establish which test was added, with no historical execution or code repair.
