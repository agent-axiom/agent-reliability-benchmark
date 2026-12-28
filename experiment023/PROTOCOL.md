# 023 · Can Harder Tests Make Benchmarks More Reliable?

Frozen locally before collecting the new answers. The task is test attribution using the exact 128 fixes, four projects and 32 four-question blocks of [022](../experiment022/PROTOCOL.md). The pilot consists of the 2,560 published 022 responses. The runner makes 2,560 fresh calls using the same prompt, model revisions and decoding adapters, with new cyclic shifts of two and three places. No answer feedback or conversation history. Nonletters and hosted length stops count as errors. All paid attempts share one $5 ledger. Local answers are constrained to four tokens, hosted replies are parsed from free text.

## Primary comparison

Does selecting on 20 hard questions more often yield a model within one answer of the best on a separate 32 than selecting on 20 random questions? Use the +2 menu for both stages. Report the paired difference in success rates, exact best including ties, mean accuracy gap in percentage points, and selection ties. A positive difference describes this panel only. No independent-trial significance test on overlapping splits.

For each seed 0 through 4095, sort the eight blocks within each framework by ascending SHA-256 of 023:seed:block using decimal numbers and global block IDs 1 through 32. Reserve the last two entire blocks per framework. The other 96 questions form the selection pool. No test option crosses the boundary. Order the pool within each project using the same hash with case ID in place of block. Use this order for random sampling and all ties in curating the suite. Use equal counts from all four projects, with nested prefixes of size 8, 16, 20, 32, 48, 64 and 96.

Use only per-question pilot statistics in the eligible pool. Compare random with four stable rankings.

* Hard ranks by most incorrect responses out of 20.
* Cloud split ranks by the number of hosted model pairs differing in correctness, summed across the two pilot menus. Each menu contributes k times (4 minus k) for k correct hosted answers.
* Local hard ranks by most misses across 12 local answers.
* Easy ranks by fewest errors out of 20.

All ten candidate stacks are scored on identical selected questions. A tie for the lead shares weight equally. On the holdout, measure the gap against the highest accuracy of the candidate set. Compare every selection policy on each identical split. At 96 questions every strategy must agree. Additional checks repeat both stages at +3 and change only the evaluation order from +2 to +3. Separately restrict candidates to the four hosted stacks for a local-pilot-only comparison with random on +2. This separates pilot models from candidate models. Main results reuse model identities.

## Twenty versus one hundred

To fit 100 balanced selection cases with intact holdout blocks, repeat the +2 protocol reserving one block per project (16 questions). Draw 25 per project from the 112 eligible cases for the random 100 baseline. Compare to the five 20-question policies on the same splits. Report mean gap, exact and within-one success. One answer now spans 6.25 points, so do not compare these percentages directly with the 32-question validation.

These are retrospective selection simulations using a fixed bank. Pilot costs are sunk only when prior responses exist. A shorter suite reduces future selection calls, not necessarily total discovery costs. The same models and prompts may have stable blind spots. The pilot has seen these defects. This is neither a new-defect replication nor a historical pytest execution.
