# 028 · Is a Benchmark Better Than a Prior?

Frozen before collection. The decision is which of four hosted candidates to deploy for this task. The six local models estimate difficulty. Keep the ten stacks, revisions, prompt, budgets and parser from 027. Use two answer orders for each local model and all four cyclic orders for hosted models. Score nonanswers and length stops as misses. Reserve costs before requests against one $5 cap including retries. No response from an earlier run counts as a fresh response.

## Evidence and split

We selected 32 previously unused fixes per project from the same four Git histories. These are disjoint patches, not a chronological forecast. Exclude earlier PRs, commits and test names. Group related symptoms in fours and permute menus with one correct position per letter per block. One answer names a test added by the actual patch. No historical test execution. This is a controlled test of model selection on regression-test identification.

Keep the 4,096 deterministic splits and draws from [027](../experiment027/PROTOCOL.md) by ordinal position (reuse the C001–C128 hash keys for P001–P128). Hold out two intact menu blocks per project. The other 96 cases are eligible. Only eligible pilot responses enter sampling. Evaluate the selected model on all 32 held-out cases across four answer orders. These are paired, overlapping splits on a fixed bank. They are not independent trials.

## Five decisions

1. Prior selects the highest accuracy on the 128 other fixes in 027, using all 512 presentations per candidate.
2. Cheap selects the lowest total API cost recorded for the same 512 presentations in 027. Both static rules require zero new benchmark calls.
3. Random takes a uniform draw per project and chooses the highest presentation accuracy.
4. Weighted uses the 027 tilted quotas by difficulty within each project and gives each project and tier equal total weight. At size 20 take three hard, one middle and one easy per project. Score with relative weights 1, 3 and 3.
5. Blend uses exactly the weighted answers. Combine the prior accuracy with 20 effective questions of weight and the weighted accuracy with n questions of weight. This fixed shrinkage rule is a heuristic.

Always break equal estimated scores by lower historical cost, then by listed model order. No tie on a short test receives partial credit. In each split, regret is the held-out accuracy of the best available candidate minus the held-out accuracy of the actual pick, in percentage points. Any joint winner has zero regret. Include every split. Count switches that help, hurt or leave accuracy unchanged relative to Prior.

## Decision rule

The single primary comparison is Weighted at n = 20 versus Prior across all four candidates. Success means strictly lower mean regret, equivalently positive average held-out accuracy gain. Also report all six pairs, n = 16, 20, 32, 48 and the other policies. Report mean incremental hosted evaluation cost from actual sample tokens, excluding the held-out audit, historical collection and local compute. The replay reuses a full response matrix. No claim of savings without specifying deployment volume and the cost of an error.
