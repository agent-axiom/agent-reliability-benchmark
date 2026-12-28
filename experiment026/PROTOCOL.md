# 026 · Can a Benchmark Know When to Abstain?

Frozen before inference. The primary pair is GLM-5.3 Flash vs GLM-5.3, closest by total hits in [025](../experiment025/) (461 and 450 out of 512). Keep that pair regardless of this run. Prior ranking by hits in 025 is Sol, Luna, Flash, GLM-5.3. No previous outputs enter selection.

## Data and sampling

Reuse the exact 128 fixes and 4,096 block splits from [024](../experiment024/PROTOCOL.md). Swap positions B and C on the initial 024 menu before rotating. The resulting prompts are new for each case relative to both 024 and 025. Six local pilots each see two orders, four hosted candidates each see four. Keep revisions, decoding and budget controls from 025 with a fresh shared $5 cap including retries. Invalid replies count as misses. All 3,584 scored responses are fresh.

Within each project hold out two entire four-question menus and rank the remaining 24 questions by local mistakes out of 12. Take five per project (20 total). For each order compare the two candidates by hits. The held-out reference is the sign of their pooled score difference on 32 separate questions times four orders. Neither ranking nor the decision sees that reference.

## Primary comparison

Pooled names the model with more hits across the four orders and abstains on a tie. Three requires that the pooled winner also win at least three orders strictly. Both cost 80 hosted calls per model. Measure coverage (fraction of decisive holdouts with a pick) and selective risk (wrong picks divided by all picks on decisive holdouts). A lower risk than pooled means better targeting than randomly discarding pooled picks at the same coverage, in expectation. Report zero coverage as undefined risk. As a practical target fixed in advance, ask whether Three reduces risk and reaches at most 5% risk while retaining at least 50% coverage. This is descriptive, not a confidence guarantee.

Report correct and incorrect picks withheld relative to pooled. Report recommendations on tied holdouts separately. They lack a reference winner. For an illustrative loss, a wrong pick costs one, an abstention costs 0.2, a correct pick costs zero. Exclude tied holdouts. Compare against always deferring and always picking the 025 leader.

## Sensitivity

Run all six pairs, hard and random sampling, sizes 8, 16, 20, 32 and 48. Also require all four strict order wins, pooled leads of at least four or eight hits, or use the first order alone with ties deferred. At size 20 repeat all policies after removing a paired presentation whenever either model returned an invalid answer, in both selection and holdout. No replacement. A zero count of valid presentations for an order gives no vote. Record a zero-information holdout as a tie.

Repeated splits overlap and rotations share the label. One completion per menu mixes presentation effects and sampling noise. The fixed bank and prior ranking use the same defects. Success means predicting a winner on separate questions within this bank. The label is Git patch membership, without historical test execution or repair.
