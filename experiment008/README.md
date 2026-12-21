# 008 · Can an Agent Learn Across Tasks?

Transfer in **test selection**. Given one symptom and four test names, select the one that fails on the parent and passes after the fix. This uses the task from 005, not the code-writing task from 006–007. The 16 target PRs and target tests are held out from 005. This is a retrospective split within one SDK, not a chronological forecast. Public source may have been seen in training. Curators knew the fixes.

## Frozen design

Each model receives 16 defects × 3 conditions × 4 cyclic orders. All decisions use separate contexts. No new result is fed to a later decision. The only memory is one previous episode from that model in the frozen [005 archive](../docs/lab/real-bugs/experiment005.jsonl). The episode contains the old symptom, the model's selected test and the verified test, without answer letters. Prefer the first incorrect valid choice, otherwise the last valid choice. Some models have no mistakes to retrieve.

* Cold uses the 005 prompt unchanged.
* Near retrieves the highest Jaccard overlap of word sets across the symptom and all four names. Ties use ascending source id. The retriever never sees which target option is correct.
* Far rotates the same multiset of retrieved episodes across targets. Choose the cyclic shift maximizing total rank distance while changing every assignment. This controls overall example frequency, total memory text and the mix of successes and errors. It is a shuffled control, not necessarily the least similar example for each task.

Primary metric is the number of model–defect pairs correct under **all four** orders, out of 160 per arm. Compare Near to Cold and to Far. Gains and losses are paired against Cold. Secondary accuracy counts all 640 decisions per condition. Rotations are correlated, not independent samples. A positive difference can indicate useful in-context transfer. No weights change. This does not test persistent learning or autonomous memory writing.

## Reproduce

Use the 005 Python environment, the pinned [SDK](https://github.com/openai/openai-agents-python) history and the same model weights as 005. See [license](../experiment005/UPSTREAM-LICENSE). Each case contains the parent and fix hashes, four full test ids, symptom and verified target. Use a fresh output directory. The model receives only unqualified names without parameter values. The original suite is diagnostic only. The four selected nodes from the fixed tree run against both revisions.

```sh
python experiment008/verify_cases.py SDK CHECKS
python experiment008/run.py local OUTPUT WEIGHTS_FOR_ONE_MODEL
# Optional paid run, shared $5 ledger per output directory
python experiment008/run.py cloud OUTPUT ENV_FILE
```

Repeat local for six weight directories. Drivers reuse MLX masked letters, OpenAI constrained JSON and GLM tool calls from 005. Invalid responses count as misses.

## Audit

The fixed study design and cases are in commit 11db872. No target test name, even after removing module, class and parameter values, appeared among the 96 source options. Related behaviors and shared test modules remain possible. The verified test was selected by the curator among tests that changed from failure to pass. Distractors are three stable passing tests from the same module ranked by symptom word overlap, with distinct names. A patch can have several relevant tests beyond the four shown.

The original pre-fix modules also had failures on T10, T13, T15 and T16. Their causes were not adjudicated. T03 had skipped tests. No skip, error or ambiguous comparison was admitted among the 64 selected nodes. See the original counts in the [case records](../docs/lab/transfer/experiment008-cases.jsonl).

The retrieved memory contains a prior mistake in 83 of 160 assignments, including repeated use of the same source. GPT-6.2 Sol received only successful examples. Memory content varies by model, so cross-model contrasts do not isolate model ability. The control reuses exactly those episodes, including the same corrections.

Run `python3 experiment008/replay.py` to validate the published records and regenerate the scores offline. Append `OUTPUT CHECKS` to assemble fresh records from driver output. Match memory_id and model to id and model in experiment005. Answer and code refer to the displayed rotation. To recover the selected test, add the zero-based letter index to rotation modulo four. Cost is reported in units of 10⁻⁸ USD, excluding previous experiments and local computation.

[Explore individual choices](https://reliability.kosarevsky.dev/lab/transfer/) · [Decisions](../docs/lab/transfer/experiment008.jsonl) · [Scores](../docs/lab/transfer/experiment008-scores.csv)

### Two cases worth inspecting

* On T11, Sol missed in every mode. In the cold condition it chose `test_input_guardrail_exception_reports_completed_results` in all four rotations. That test already passed before the fix. The failing node was `test_input_guardrail_tripwire_snapshot[False]`. A plausible name can point at a test with no ability to distinguish revisions.
* Phi-4 Mini chose C on 34/64 cold decisions, 51/64 with retrieval and 49/64 with shuffled examples. C is correct 16 times. The extra context coincided with stronger position bias. This observation does not identify its cause.

## Results

|Condition|Robust / 160|Cloud / 64|Local / 96|Choices / 640|Gained|Lost|
|---|---:|---:|---:|---:|---:|---:|
|Cold|74|53|21|445|0|0|
|Retrieved|65|56|9|415|6|15|
|Shuffled|64|53|11|416|7|17|

Retrieved beat shuffled on five robust pairs and lost four. That one-pair gap reverses on individual choices. The sample offers little evidence that lexical retrieval reliably improved selection. The cloud gain over cold came entirely from the net three gains of GLM-5.3 Flash. All six local configurations lost robust hits with retrieval. Interface, inference settings, model size and memory content differ across groups. These are descriptive comparisons on 16 cases, with no independent repetitions or causal attribution to hosting. One invalid cold choice counted as a miss.

768 hosted decisions cost an estimated $0.23829 before discounts. The other 1,152 decisions were local.
