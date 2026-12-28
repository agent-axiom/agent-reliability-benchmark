# 027 · Can We Correct Benchmark Selection Bias?

Frozen before inference. Keep the GLM-5.3 Flash vs GLM-5.3 contrast from [026](../experiment026/PROTOCOL.md). Use the same 128 fixes, six local pilots and four hosted models. Swap the last two options on the initial 024 menu before left rotation. All 3,584 responses are new. Keep the same revisions, prompt, local two orders and hosted four orders, scoring and shared $5 cap including retries. Invalid answers count as misses. No prior predictions enter the scoring.

## Primary correction

Use the 4,096 seeded block splits from [024](../experiment024/PROTOCOL.md). Each project has 24 eligible questions and eight held out. Within each eligible pool, rank by the number of errors across the 12 fresh pilot responses, most first. Break ties with the 024 seeded order. Divide each project into three equal rank tiers of eight. Shuffle within each tier by ascending SHA-256 of the UTF-8 string 027:seed:Cnnn with a decimal seed and the three-digit case number. Take three hard, one medium and one easy question per project. Every eligible question has positive inclusion probability under this sampling design.

Compare two estimates from the **same 20 questions and same 80 calls per candidate**. Tilted gives all questions equal weight. Weighted gives every project-tier cell equal total weight, so the three hard questions each have one third of the weight of a medium or easy question. This is inverse inclusion weighting for equal-sized tiers. No weights can recover an unobserved tier from a deterministic hardest-only suite.

The quantity to estimate is the left model's accuracy minus the right model's accuracy in percentage points on all 96 eligible questions over four rotations. Compute signed bias as the mean of estimate minus target over splits. Primary success means smaller absolute bias for Weighted than Tilted. Separately compare mean absolute error per split and root mean square error. The full pool is a finite-population reference that includes the short test. It is never used for ranking, sampling or weighting.

## Generalization and controls

Predict which model wins on the 32 separate questions over all four orders. Compare signs exactly. Report wrong, right and tied picks on decisive holdouts, coverage, risk among picks and accuracy with half credit for ties. Separate held-out ties. Report held-out gap MAE. An improvement in signed bias need not improve prediction. Report all six hosted pairs. Use the hard-only and random policies from 026 and a third stratified design with more even allocation and equal total weight per cell. Each row uses equal project quotas.

| Suite size | Tilted and Weighted per project | Balanced per project |
|---|---|---|
| 16 | 2,1,1 | 2,1,1 |
| 20 | 3,1,1 | 2,2,1 |
| 32 | 5,2,1 | 3,3,2 |
| 48 | 7,3,2 | 4,4,4 |

At size 20 also drop each paired presentation where either response is invalid, in selection, pool and holdout. Keep the original item weights, normalizing by total remaining presentation weight in each set. This is a sensitivity check with a different denominator. Reject an empty denominator.

The overlapping splits and four orders of a question are dependent. This is a descriptive evaluation on one bank, not a generalization guarantee. Models match symptoms to test names from a real patch. Correctness is based on Git membership, without executing historical tests.
