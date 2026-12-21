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
