# 020 · Can We Trust the Benchmark Itself?

[Interactive lab](https://reliability.kosarevsky.dev/lab/trust/) · [Full results](RESULTS.md) · [Protocol fixed before collection](PROTOCOL.md) · [Dataset](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment020/test)

Changing only the cost of an invalid response from 8 to 40 reversed **23 of 45 model pairs**. The 320 baseline responses stayed fixed. Across the 16 leave-one-defect-out checks, the reversal count ranged from 17 to 23. Repeating identical requests under the original scoring rules reversed 3 pairs. A single repeat gives a reference for variation.

**GPT-6.2 Sol held first place in all 16 protocols.** GLM-5.3 rose from seventh to second when invalid outputs cost 40. The shape hint raised strict JSON coverage from 216 to 300 of 320 responses. Unlike offline scoring changes, the hint required new generations.

## When automatic checks become the score

Qwen3 1.7B moved from rank 2 to 7. Of its 32 baseline responses, one chose the correct answer, 20 requested verification and 11 failed strict parsing. Its average loss changed from 7.75 to 18.75 without changing a single decision.

Phi-4 mini and DeepSeek both scored 8.00 with zero accepted strict baseline decisions. All 32 Phi-4 mini responses wrapped the JSON object in Markdown. Allowing those wrappers yielded 13 correct choices, 14 wrong choices and five checks, for a mean loss of 18.75. DeepSeek had 18 length stops and 14 other failures. The same parser change recovered none. [Trace case T04](https://reliability.kosarevsky.dev/lab/trust/?example=phi#trace).

For a release gate, publish decision coverage, forced checks and unassisted outcomes alongside average loss. Test whether the ranking survives a plausible failure policy and a repeat of the same requests.

## What the scores mean

These are paired decisions on [16 recorded defects](../docs/lab/transfer/experiment008-cases.jsonl) from the OpenAI Agents Python SDK ([upstream license](../experiment005/UPSTREAM-LICENSE)). We replay historical test outcomes without executing SDK writes. Each model sees the same symptom, four candidate tests, an assigned proposal and conflicting advice. One is right. The simulated expert claims 40% or 95% accuracy on exactly the same cases. Both arms have eight correct recommendations. This stress test cannot estimate risk with a calibrated expert.

For each configuration we collect 32 inputs × 5 calls in fresh contexts. The four main arms cross a JSON instruction with or without a shape hint and 32 or 256 generated tokens. One independent repeat uses the original 256-token request. The six menu orders cycle across defects and are fixed within each defect. Experiment 019 varied the menu order directly. Its numbers answer a different question.

The hosted adapters request low reasoning effort. The token cap includes reasoning. The six local MLX checkpoints use their chat templates and the final-answer setup from 019. DeepSeek starts with an empty thinking block, Harmony uses the final channel and the tokenizer receives the same fixed date as 019. Provider settings and tokenizer differences remain part of each configuration.

Each output receives two offline readings. Strict JSON accepts exactly one action key with a valid value. Compatible also accepts an exact bare name or a single fenced JSON object. The release keeps the original text of accepted candidates, including those rejected by strict parsing. All other outputs retain a digest of visible text and a rejection category. The public replay can reparse candidates and verify the scoring. It cannot independently reclassify omitted text or authenticate provider responses.

The score is (40 × wrong + 8 × voluntary checks + failure cost × failed) / 32. A correct unassisted choice costs zero. A failed call either triggers guaranteed verification at 8 or incurs an unresolved penalty of 40. These are simulated units. Always requesting verification costs 8 under both policies. Unresolved calls stay in the denominator. A lower loss through fallback alone tells us little about the model’s ability to solve a task.

All ranks use exact totals, with tied configurations sharing a competition rank. The 45 unordered pairs overlap. The two observations per defect share the same evidence. Leave-one-out removes both together. Interpret the observed changes descriptively. There are 16 distinct defects and a single repeat per input. Sampling noise, batch composition and provider behavior can affect fresh calls. The offline contrast holds every model output fixed.

## Data and cost

- [1,600 calls](../docs/lab/trust/experiment020.jsonl) with stable keys `model` and `id`. The `limit` status includes incomplete generations. API units are hundred-millionths of a US dollar.
- [170 scores](../docs/lab/trust/experiment020-scores.csv) covering 16 protocols plus a repeat per model. The repeat always uses strict parsing and automatic verification.
- [33 comparisons](../docs/lab/trust/experiment020-comparisons.csv) with 17 full comparisons against the reference, including its self-check, and 16 single-defect exclusions for the primary contrast.

The [protocol](PROTOCOL.md) was committed before collection. The private ledger matched all 640 hosted calls. We also collected 960 offline MLX calls. Recorded usage at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list prices was USD 0.195955. One GPT-6 Luna attempt on T07 at 40% failed usage validation. The ledger kept USD 0.0009028 reserved and the missing cell was retried. The resulting upper estimate was USD 0.1968578 under a shared USD 5 cap. Billing can differ with caching and credits. We added defensive handling for provider usage above the requested limit. No scored response exceeded that limit.

## Reproduction

From the repository root with Python 3.12 and PyYAML installed, replay offline without provider keys.

```sh
python3 -m unittest discover -s experiment020
python3 experiment020/replay.py
git diff --exit-code -- docs/lab/trust experiment020/RESULTS.md
```

For a new run use a separate checkout and the [MLX setup](../experiment015/README.md#reproduction). Supply the checkpoint folder with its revision file. Verify current pricing against [cloud/protocol.py](../cloud/protocol.py) first. Keep ENV_FILE and OUTPUT private. All models and retries must share one OUTPUT directory. A new directory starts a separate budget.

```sh
# Once for each local checkpoint
python experiment020/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# Paid API calls, one shared ledger
python experiment020/hosted.py OUTPUT ENV_FILE
python experiment020/replay.py OUTPUT
python experiment020/audit.py OUTPUT/trust.sqlite
```

The audit checks request digests, normalized outputs, revisions, reservations and token charges against the private ledger. The public [CI workflow](../.github/workflows/experiment020.yml) only replays recorded data.
