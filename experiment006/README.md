# Experiment 006 · Can an Agent Write the Missing Test?

Frozen protocol. One generated Python test per configuration and per historical defect from 005. No feedback, retries for transport only. The model gets a curated symptom, focus note, import and helper context and a neighboring example from the parent. No fix, target test, answer list or post-fix test tree. The curator knows the fixes. Public code may be in training. This measures guided test writing.

Append the function to the same parent module on both SDK revisions. For B18 use the older session module. Extract fenced Python or plain code, no manual repair. Require one test_regression function with an assertion. Reject unsafe or unsupported code. Run in isolated containers. A stable candidate needs five fresh parent call failures and five fixed passes. Screen one pair first, stop on a failed criterion. Collection, dependency, timeout, setup, skip and teardown failures never count. Inspect each stable candidate for causal relevance before counting. Report raw and confirmed results, including all non-runnable attempts in the denominator. Each positive covers one defect in one SDK, not arbitrary projects.

## Inspect the evidence

[Interactive explorer](https://reliability.kosarevsky.dev/lab/missing-test/) · [Results](RESULTS.md) · [Raw attempts](../docs/lab/missing-test/experiment006.jsonl) · [CSV](../docs/lab/missing-test/summary.csv) · [Historical cases](../experiment005/cases.json)

The protocol was committed as 2da6ffd before generation. The model receives the task in tasks.py. Context extraction uses the parent revision, including an excerpt of a neighboring example plus module imports and helper signatures. The cap is 768 output tokens including reasoning, with a 500-token prompt instruction. OpenAI uses low reasoning effort, GLM disabled thinking and zero temperature, and MLX direct greedy generation. No automated repairs. A response can include a Markdown fence, in which case the first closed Python or unlabeled block is used. See evaluate.py for the exact syntax, import and shape filter. A single pytest.mark.asyncio decorator is allowed. The filter excludes some valid alternatives and does not provide a security boundary.

Every admitted response runs in a disposable Python 3.12 Linux container without network access, as a non-root user with read-only source and fixtures, a temporary writable volume, resource limits and a timeout. For each pair the fixed SDK runs first, then its parent. Each trial starts a new container. Passing both sides does not identify the bug. A call-stage failure can be an assertion or the underlying bug raising an exception. A single reviewer checked the stable pairs against the generated test, parent failure and documented symptom. This was not independent peer review. The upstream positive controls use the original reporter's regression test from the fix tree on both source revisions. See controls.json for the [fixed, parent] status pairs.

Model-generated code is untrusted data. The browser displays it as text. Never execute the response log on a workstation. Do not treat the review flag as a general security guarantee. The SDK context is from [OpenAI Agents Python](https://github.com/openai/openai-agents-python), see the [upstream MIT notice](../experiment005/UPSTREAM-LICENSE).

## Replay

From repository root, run `python3.12 experiment006/report.py` for offline scoring of recorded pairs, and `python3.12 -m unittest discover -s experiment006` for integrity checks. CI never executes generated Python. In the JSONL, pairs are [fixed, parent], accepted is the reviewed verdict, and selection_hits refers to the four choices in Experiment 005. In the CSV, selection_robust counts cases selected correctly in every order in 005. Cost uses 10⁻⁸ USD per api_unit.

To run the historical checks on a dedicated disposable Docker host, use fresh directories outside the repository. The source checkout needs the commits pinned in Experiment 005. The following commands use recorded outputs without API calls. Review the inputs before execution.

```sh
git clone https://github.com/openai/openai-agents-python.git /tmp/sdk006
docker build -f experiment006/Dockerfile -t anvil-exp006:local experiment005
mkdir -p /tmp/replay006/runs
python3.12 experiment006/split.py /tmp/replay006/runs
python3.12 experiment006/control.py /tmp/sdk006 /tmp/replay006
python3.12 experiment006/evaluate.py /tmp/sdk006 /tmp/replay006
```

For new generations replace the split step with `python3 experiment006/generate.py local /tmp/sdk006 /tmp/replay006/runs /path/to/weights/MODEL` for each previously used MLX checkpoint and `python3 experiment006/generate.py cloud /tmp/sdk006 /tmp/replay006/runs /path/to/.env` for the four hosted setups. Cloud generation incurs fees, capped via a shared $5 reservation ledger per output directory. Reuse that directory on retry. Fresh outputs require new manual review. Scores are specific to this context, helper availability, decoding and output limits. One attempt per case does not measure generation repeatability.

To regenerate from the replay directory after confirming reviews, run `python3.12 experiment006/report.py /tmp/replay006 /tmp/sdk006`. It checks prompt and source hashes and writes the local release files. The archived verdicts apply only to these exact responses. Matched counts from 005 are descriptive. Selecting among four names in every order and generating one test with a hint involve different inputs and scoring rules.

## Interpretation and follow-up

The best selection setup from 005, GPT-6.2 Sol, selected the right test in all four orders on 24 cases and wrote a verified test on six. Across ten configurations, 109/240 passed the source filter, 36 passed on the fixed SDK, 24 of those also passed on the parent and 12 verified submissions covered seven distinct bugs. This includes 314 isolated executions of generated tests under the main protocol. For GPT-OSS, 23 responses failed parsing or compilation and one lacked an assert. No GPT-OSS test reached execution. These outcomes depend on the decoding and code extraction protocol.

[Diagnostic counts](../docs/lab/missing-test/diagnostics.csv) include source filters, the last recognized exception class on a failed fixed run, missing fixtures and a fallback category. These are symptoms, not adjudicated root causes. The 005 vs 006 comparison is descriptive and was added after inference.

An exploratory [name-only replay](../docs/lab/missing-test/name-only.csv) changed the single top-level test function identifier to test_regression if that edit alone cleared screening. There were 19 eligible responses (6 Qwen2.5 3B, 13 Qwen3 4B). Three passed on both versions. None produced a new qualifying pair. Reproduce with `python3.12 experiment006/names.py /tmp/replay006` after the main replay, then `python3.12 experiment006/sensitivity.py /tmp/replay006`. No changes to primary scores.
