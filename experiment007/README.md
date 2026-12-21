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
