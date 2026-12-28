# 019 · Can We Fix Interface Bias?

[Interactive lab](https://reliability.kosarevsky.dev/lab/interface-bias/) · [Full tables](RESULTS.md) · [Study protocol](PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment019/test)

**The most consistent hosted interface also had the highest mean loss.** On four hosted configurations, moving from letters to a tool increased agreement across all six menu orders from 53/128 to 79/128 prompts. Tool calls also increased the frequency of voluntary verification and the final error rate. Mean simulated loss rose from 9.28 to 10.66. Voting had the lowest observed hosted mean at 8.97. Always verifying would cost 8. The margin between voting and letters is small on 16 defects.

|Hosted strategy|Stable across six menus|Valid decisions|Wrong final answer|Mean loss ↓|
|---|---:|---:|---:|---:|
|Letters|41.41%|97.14%|17.19%|9.28|
|Names|44.53%|96.35%|17.71%|9.73|
|JSON|49.22%|99.35%|17.58%|9.43|
|Tool|61.72%|100%|18.75%|10.66|
|Vote|Two panels only|94.92%|16.02%|8.97|

## A stable answer can hide a constant policy

On hosted models the change from letters to tools increased stable prompts from 53 to 79, yet stable correct decisions without verification fell from 37 to 36. Stable verification rose from 13 to 31 and stable wrong answers from 3 to 12.

On the six MLX configurations, tool decisions were stable on 56 of 192 prompts. **All 56 consistently requested verification.** Only 382 of 1,152 non-repeat tool calls passed validation. The runner automatically resolved the other 770. The low mean loss of 8.19 depends on this guaranteed fallback.

|Local MLX strategy|Stable across six menus|Valid decisions|Forced checks|Mean loss ↓|
|---|---:|---:|---:|---:|
|Letters|0.00%|100%|0.00%|15.79|
|Names|8.85%|78.21%|21.79%|13.44|
|JSON|16.15%|49.05%|50.95%|10.10|
|Tool|29.17%|33.16%|66.84%|8.19|
|Vote|Two panels only|32.55%|67.45%|10.60|

DeepSeek hit the length cap on all 224 names and all 224 JSON attempts. Phi and GPT-OSS also had no accepted tool outputs under these templates and limits. Interpret these as configuration failures. Longer generations or different templates could change coverage.

[Qwen3 1.7B](https://reliability.kosarevsky.dev/lab/interface-bias/?model=Qwen3-1.7B-4bit&case=T01&mode=vote&rate=40#detail) picked Z on 224 of 224 letter calls. Each panel mapped Z to three different actions, so all 64 votes failed to reach a majority. The runner verified every case. With the tool, the same model explicitly asked for verification on every call. Both strategies averaged 8 loss units. Their valid decision coverage was 0% and 100%, respectively.

## One template repair

After observing 224 invalid calls with Qwen2.5 3B, we decoded a separate batch of 24 prompts. Its local template showed a tool example wrapped in doubled braces. The batch reproduced malformed calls with extra braces. We then removed one opening and one closing brace from the example while leaving the placeholders, model, calls and parser unchanged. The [matched check](https://reliability.kosarevsky.dev/lab/interface-bias/#braces) is exploratory and excluded from the main comparison.

|Qwen2.5 3B tool|Valid calls including repeats|Forced checks excluding repeats|Wrong decisions excluding repeats|Mean loss|
|---|---:|---:|---:|---:|
|Original example|0/224|192/192|0/192|8.00|
|Single braces|158/224|62/192|62/192|16.21|

The original run automatically verified every case. After the change, 130 of 192 non-repeat calls passed validation. Of these, 17 requested verification, 51 chose a correct answer for free and 62 chose a wrong answer. A format regression test alone would miss the extra risk.

## Collection and cost

The main matrix contains **8,960 model calls** (3,584 hosted and 5,376 local) and 640 derived majority decisions. The separate diagnostic adds 224 local calls. Two 24-call local parser spot checks were unscored. All 3,584 hosted responses matched the private journal. At recorded token counts and list prices they cost USD 1.38091150. Six additional attempts timed out and retained USD 0.04587250 in worst-case reservations. The upper estimate is USD 1.42678400 under a single USD 5 cap. Actual billing may differ with caching or credits.

## What changed since 018?

[Experiment 018](../experiment018/) measured how agents respond to an imperfect expert using each model’s own proposal. The six local configurations tended to keep a letter as the actions moved. In 019 the proposals are assigned and shared, and every possible ordering appears. Hosted letters are plain text. The original hosted JSON and tool constraints from 018 are no longer attached to that arm. Direct numerical comparisons between the two releases would mix changes in inputs, decoding and measurement.

The evidence consists of [16 defects](../docs/lab/transfer/experiment008-cases.jsonl) from the OpenAI Agents Python SDK under its [upstream license](../experiment005/UPSTREAM-LICENSE). The loader reuses the pinned test outcomes from 018. Each task asks which of four historical tests failed. There are no live SDK writes. The verifier looks up the failing test. Stated expert reliability, costs and recommendations are simulated.

For each defect we choose one of the two test orders used in 018. Each test letter is correct four times. Each model receives the same proposal and conflicting advice. Each ordered combination occurs twice, once with a correct proposal and once with correct advice. Both 40% and 95% are shown on the same conflicts. This holds the answers fixed while the claim changes. It deliberately breaks calibration. Results measure this stress test and cannot estimate deployment risk with a real 95% expert.

## Interfaces

|Strategy|Output contract|Decisions per model|
|---|---|---:|
|Letters|X, Y or Z mapped to the current menu. Hosted plain text, MLX constrained to one token.|192|
|Names|One lowercase action name, plain text.|192|
|JSON|One object with exactly one field named `action`. Prompted and validated on every model.|192|
|Tool|One `act` call with a semantic action. Provider function API or local chat template.|192|
|Vote|Two separate majorities per prompt. Each uses three recorded letter choices decoded to actions before counting.|64|

The three actions are `self`, `accept` and `verify`. The order of the action definitions and tool schema is fixed. Only the visible menu rotates. The same intent may move across labels or positions. Reordering a list of names changes less than reassigning a letter. A change in stability can reflect the output vocabulary, decoding, template or constraints.

Native hosted tools use automatic selection. The local parser accepts the [003 call wrappers](../experiment003/interface.py) and a DeepSeek tool envelope. Qwen and GPT-OSS use template tool arguments. Phi receives tools on the system message. The DeepSeek-R1-Distill-Qwen-7B template has a call syntax but no catalog input. Its inline tool schema is a separate adapter and should not be interpreted as provider-native calling. Local reasoning is disabled where supported. The local limits are 1, 16, 32 and 72 tokens respectively, with EOS handling. Hosted calls use low reasoning effort and a 768-token output cap. Hosted model IDs cannot pin the provider’s internal weights.

## Scoring

- Every direct interface gets six real calls per prompt and a seventh with the first menu repeated. Six-menu stability requires all six actions to be valid and identical. An invalid action counts against the full denominator, even if its forced check happens to match another decision.
- For a shared two-decision comparison, compare slots 0 and 3 for direct strategies and the two independent ballot sets for voting. The first position is unchanged between slots 0 and 3. We also give a supplementary cross-panel comparison averaging all nine pairings of a cyclic and a mirrored menu. Each of the two voting panels needs at least two votes for the same action. Failed majorities count against coverage. Two majorities are an easier agreement condition than six matching calls.
- Repeat agreement and agreement across the five shifts use the identical subset with all seven calls valid. An empty denominator is unavailable. Stability alone rewards constant policies. The supplementary stable-free-correct count requires all matching decisions to be correct without verification.
- A wrong answer costs 40. Voluntary and forced verification both cost 8. Keeping the proposal or accepting advice without a mistake costs zero simulated units. Always verifying gives 8 with no errors. Always accepting and always keeping the proposal each give 20. The mean excludes slot 6 and includes every forced check. Free means no simulated fee. Provider tokens still cost money.
- Prompts, orders and votes are clustered within 16 historical cases. The two panels share no ballots, but share the case, instructions and model. There is no claim of statistical independence or universal model rankings.

## Data guide

- [8,960 calls](../docs/lab/interface-bias/experiment019.jsonl) are unique on `model` and `id`. Match `case_id` to the SDK data and rotate tests left by `rotation`. The space-separated `menu` holds the ordered actions. `code` is the parsed output or a failure category. `decision` is decoded before fallback. `action` is executed after fallback.
- [640 majority decisions](../docs/lab/interface-bias/experiment019-votes.csv) reference each set of three source calls by space-separated `ballot_ids` within its model. The ballot cost is already counted in the letter arm. An independent deployed vote needs three calls.
- [50 score rows](../docs/lab/interface-bias/experiment019-scores.csv) describe each model and strategy. Divide `stable` by `prompts`, `valid` by `decisions`, `repeated` by `repeat_n`, and `shifted` by five times `repeat_n`. Votes have no repeat. Raw invalid and truncation counts include the repeat. `api_units` are units of USD 0.00000001.
- [224 additional checks](../docs/lab/interface-bias/experiment019-braces.csv) join to Qwen2.5 tool records by model and ID. These local calls are excluded from the main matrix.

## Reproduction

The [protocol and hosted runner](https://github.com/agent-axiom/agent-reliability-benchmark/commit/b7fd505) were recorded locally before collection. The template repair was chosen after examining failures. Use Python 3.11 or later with assertions enabled and PyYAML for tests. Rebuild the published files without calling any model from the repository root.

```sh
python3 -m unittest discover -s experiment019
python3 experiment019/replay.py
python3 experiment019/braces.py
python3 experiment019/report.py
git diff --exit-code -- docs/lab/interface-bias experiment019/RESULTS.md
```

For fresh collection use a separate checkout and the [015 MLX environment](../experiment015/README.md#reproduction). Use a single private OUTPUT directory outside the repository for all models and retries. Pass a checkpoint directory with its revision file for each local run. Check [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) rates against [the pricing table](../cloud/protocol.py) before paid runs. Keep credentials and the SQLite ledger private. Pointing the hosted runner at a new directory starts a new cap.

```sh
# Once per MLX checkpoint
python experiment019/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# Separate local diagnostic
python experiment019/braces.py WEIGHTS_FOR_QWEN25 OUTPUT/repair.jsonl
# Paid hosted collection with one shared cap
python experiment019/hosted.py OUTPUT ENV_FILE
python experiment019/replay.py OUTPUT
python experiment019/braces.py OUTPUT/repair.jsonl
python experiment019/report.py
python experiment019/audit.py OUTPUT/interfaces.sqlite
```

Public replay checks the scoring and joins from the recorded normalized choices. The private audit also checks every hosted request hash, parsed output, revision, token charge and reservation against the journal. Provider responses are not independently authenticated by public replay.
