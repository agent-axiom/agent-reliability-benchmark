# 007 · Can an Agent Learn From Its Own Failure?

Paired, within-task revision on the same 24 historical OpenAI Agents SDK Python defects and ten models as [006](../experiment006/README.md). Learning here means immediate repair. No weights change and no knowledge carries to another bug.

|Policy|Information beyond the original guided prompt|
|---|---|
|one-shot|None, reuse the exact 006 response and verdict|
|retry|Fresh generation with a short retry instruction, no draft or evidence|
|review|Own first draft (up to 3,200 characters) and revision instruction|
|feedback|Review plus the first old-version pytest status and diagnostic lines, or static rejection reason|
|repository|Feedback plus a second example from the old test module, ranked by word overlap with symptom and focus, up to 1,600 characters when available|

Every new policy submits its own single answer even if it breaks a working test. No best-of selection, oracle fallback or access to the patch or fixed run in prompts. Each starts independently from 006. All calls use the same 768-token output ceiling as 006. Context lengths differ. The retry prompt varies to avoid exact greedy repeats. Repeated code can still occur.

Primary endpoint per policy = reviewed reproductions / 240. Report paired gains among original misses and losses among original successes separately. A pass requires the 006 static gate, then five consecutive paired runs passing on the fix and failing on the parent, then review of the failure against the symptom. Stop on first mismatch. Test infrastructure errors do not count as reproductions. A raw failure on old code is often the desired result.

## Reproduction

Use the SDK checkout, local weights, Docker image and prepared trees from 006. OLD is the private 006 working directory including checks and parent logs. OUT is a fresh directory. Link OUT/trees to the same prepared trees. Commands run from repository root.

```sh
python experiment007/study.py local SDK OLD OUT/runs WEIGHT_PATH
# Optional paid step, shared $5 ledger per output directory
python experiment007/study.py cloud SDK OLD OUT/runs ENV_FILE
python experiment007/check.py OUT
```

Repeat local for each weight directory. Only run generated code inside the isolated harness. Review stable pairs in OUT/checks against parent logs before recording verdicts in reviews.json. Published test text is untrusted data.

Small guided sample with repeated defects across models, one generation per condition, different hosted snapshots possible, manual adjudication and no held-out transfer test. Results are descriptive. A difference of one test moves a single model by 4.17 percentage points.

## Published data

[Case explorer](https://reliability.kosarevsky.dev/lab/repair/) · [All 960 new responses](../docs/lab/repair/experiment007.jsonl) · [Scores](../docs/lab/repair/experiment007-scores.csv) · [Baseline](../docs/lab/missing-test/experiment006.jsonl) · [Upstream license](../experiment005/UPSTREAM-LICENSE)

Run `python3 experiment007/paired_report.py` for offline replay from the released records, or append `OUT SDK OLD` to rebuild from private logs after review. Join on model and id. Each pair is [fixed, parent]. Units are incremental API cost in 10⁻⁸ USD. Local compute and previous 006 calls are excluded. The CSV distinct column counts unique defects within each model and policy. Pool across models by unique id in the JSONL, never by summing that column.

## Results

|Policy|Verified / 240|New hits / 228 misses|Lost / 12 hits|Distinct bugs / 24|
|---|---:|---:|---:|---:|
|One-shot|12|0|0|7|
|Retry|12|4|4|9|
|Self-review|14|4|2|7|
|Execution feedback|17|6|1|7|
|Repository context|21|10|1|11|

The same total can conceal churn. A fresh attempt recovered four misses and broke four working tests. Execution feedback increased the count but covered only seven distinct bugs. Repository context yielded the broadest coverage, with GPT-6.2 Sol accounting for 10 of its 21 hits. Even that policy left 219 of 240 model–defect pairs unsolved. Of these, 123 were filtered, 70 did not pass the fixed SDK and 26 passed both revisions.

Two results deserve caution. Qwen3-4B checked only a private wrapping flag on B15. Excluding that white-box check takes feedback to 16 and repository context to 20, with identical defect coverage because Sol also caught B15. Luna's repository B08 test relies on a 50 ms timing window. Excluding that as well takes repository context to 19 and ten distinct bugs. One unstable self-review failed the repeat criterion.

384 hosted calls cost an estimated $0.95272015 at configured token rates before discounts. Six local models generated 576 additional answers. The 240 original answers were reused. Only one of the six local models produced a confirmed revision in this setup. This includes formatting failures and cannot separate model ability from the local inference configuration.
