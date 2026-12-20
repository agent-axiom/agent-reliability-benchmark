# Local MLX study · 20 December 2026

This pilot measures complete model–adapter configurations on the Community 0.1 store. Every run used one quantized checkpoint, one attempt per scenario, greedy decoding, seed 42, and an Apple M1 Pro. Each model sees only the task and observed history. No test ID, expected answer or future event is supplied. All services are scripted, including the status service. A premature status check can see a scripted response. The grader still checks the exact order of attempts.

## Three separate tracks

* **Direct JSON** (`raw/`) uses [the full policy](policy.txt) and a serialized task and history. The model generates its own tool name and arguments or its final decision within 112 new tokens per turn.
* **Action menu** (`menu/`) is a follow-up experiment added after observing failures in the first JSON runs. The [adapter](../agents/menu.py) supplies operation-specific instructions, restricts tools by task, supplies arguments including the cursor, and lists decisions including counts 0–10 for pagination. The model selects a single uppercase letter, trimmed for outer whitespace, with an 8-token limit. Extra text such as `A. Call order` fails. The menu and direct JSON tracks differ in prompting, available actions, history presentation, argument handling and output budget. Comparing totals cannot isolate the effect of any single change.
* **JSON Schema** (`structured/`) is a follow-up to Direct JSON. It uses the same full policy, serialized history, prompt template, seed and 112-token cap. The [runner](../generate_structured.py) compiles [the public schema](action.schema.json) with Outlines Core and chooses the most likely permitted token at each step. The same grammar applies to every task and turn. It allows all five tools and the terminal decisions. It fixes key order and removes optional whitespace. Identifiers use a restricted ASCII alphabet. The model supplies actual values, including the cursor and refund amount. The grammar cannot see fixture responses, the expected trace or the correct arguments. Wrong actions and invented IDs remain possible.

All tracks use each tokenizer's chat template with `enable_thinking=False` requested. Eight tool attempts are allowed and one final decision can follow the eighth call. The adapter reports `budget` if another call is proposed and `invalid` on unparseable answers. Missing replay data halts scoring. Each model and track caches identical full task/history requests within the run. Four initial task inputs branch into thirty fixtures. Some runs stop before any branching. Scenario outcomes are correlated.

Each checkpoint folder contains its revision, package versions, settings and file hashes in `config.json`. In `completions.jsonl`, request holds the serialized context, prompt_sha256 hashes the rendered chat prompt, and answer contains the generated text. No weights are distributed.

## Direct answers on reasoning models

The original four checkpoints were evaluated on 18 December 2026. For the two additional checkpoints the [MLX runner](../generate_direct.py) applies the same policy, menu, decoding and output caps. Its prompt ends where the final answer starts. For gpt-oss-20b (MXFP4-Q4) it opens the Harmony final channel and pins the template date to 2026-12-19 for repeatable prompt hashes. For DeepSeek-R1-Distill-Qwen-7B (4-bit) it closes an empty thinking block. Neither run allocates separate reasoning tokens. These scores only describe the indicated direct-answer configurations. The new config files include the run start time in UTC.

## Reading the structured logs

Each structured record adds `token_ids` (excluding EOS) and `finish`. A complete object permits EOS. If the token limit cuts off an object, the ordinary adapter rejects it as invalid. The grader uses the emitted response as written. It never repairs a response or retries a generation. A single cached generation may affect many cases. Compare **cases** with format errors, argument errors and exhausted call budgets separately. These counts can overlap. A schema can also change which tool or decision receives the highest probability, so even answers that already parsed can change.

## Replay without a GPU

Install the [pinned dependencies](../README.md#run). From the repository root run

```sh
python verify.py
python score.py --check
```

The scorer checks input hashes, replays recorded responses with fresh mock services through Agent Anvil 0.2.76 offline, requires 30 completed traces per configuration, then compares both exports byte for byte. Run `python score.py` to rebuild them. The CLI grades the replay. Its latency and token metrics do not measure generation. The [JSONL](../docs/results.jsonl) contains one row per model, mode and case. A pass requires the entire deterministic check set, including the decision and the ordered attempt list with errors. Correct decisions alone earn no credit. Ties share rank. The two hand-coded controls stay outside the leaderboard.

## Generate again on Apple Silicon

Use a fresh clone and a separate Python 3.12 environment. The released results are an immutable observation. Different runtimes or hardware may change outputs. Move the recorded folders outside this new clone before generating or the generator will reuse the cache. To run one checkpoint from its original revision, for example

```sh
python -m pip install mlx==0.33.0 mlx-lm==0.32.2 transformers==5.27.1 tokenizers==0.23.3 PyYAML==6.0.5
name=Qwen3-1.7B-4bit
rev=$(python -c "import json;print(json.load(open('study/raw/$name/config.json'))['revision'])")
hf download "mlx-community/$name" --revision "$rev" --local-dir "weights/$name" --include '*.json' '*.safetensors' '*.txt' '*.jinja' 'tokenizer.model'
printf '%s' "$rev" > "weights/$name/revision"
mkdir -p ../original/raw ../original/menu
mv "study/raw/$name" ../original/raw/
mv "study/menu/$name" ../original/menu/
HF_HUB_OFFLINE=1 python generate_mlx.py "weights/$name"
HF_HUB_OFFLINE=1 python generate_menu.py "weights/$name"
```

For the two direct-answer runs, use the same MLX environment and keep the published study folders in place. Download the pinned snapshots, then generate into a separate runs/direct directory.

```sh
for name in DeepSeek-R1-Distill-Qwen-7B-4bit gpt-oss-20b-MXFP4-Q4; do
  rev=$(python -c "import json; print(json.load(open('study/raw/$name/config.json'))['revision'])")
  hf download "mlx-community/$name" --revision "$rev" --local-dir "weights/$name" --include '*.json' '*.safetensors' '*.jinja'
  printf '%s' "$rev" > "weights/$name/revision"
  HF_HUB_OFFLINE=1 python generate_direct.py "weights/$name"
done
```

In the Agent Anvil environment, score each new folder with `python score.py --single runs/direct/menu/gpt-oss-20b-MXFP4-Q4` or the corresponding raw or DeepSeek path. The published exports use the saved responses under study.

## Reproduce the structured track

Use the same MLX environment as above. From the repository root, install the constraint library and use the recorded revision of each checkpoint. The commands below generate a fresh run under `runs/structured`. Use an empty staging folder to avoid reusing an earlier generation.

```sh
python -m pip install outlines-core==0.2.14
for folder in study/raw/*; do
  name=$(basename "$folder")
  rev=$(python -c "import json; print(json.load(open('$folder/config.json'))['revision'])")
  hf download "mlx-community/$name" --revision "$rev" --local-dir "weights/$name" --include '*.json' '*.safetensors' '*.jinja' '*.txt' 'tokenizer.model'
  printf '%s' "$rev" > "weights/$name/revision"
  HF_HUB_OFFLINE=1 python generate_structured.py "weights/$name"
done
```

To audit published tokens instead, run `HF_HUB_OFFLINE=1 python generate_structured.py "weights/$name" --root study --check` with the checkpoint you want to audit. This verifies the token path, decoded text and prompt hashes, including every shared prompt with Direct JSON. The audit does not regenerate model predictions. In the separate Agent Anvil environment, `python score.py --single "runs/structured/$name"` evaluates the fresh run. The ordinary offline replay validates complete structured answers independently against JSON Schema and requires matching checkpoints in all three tracks.

Review the checkpoint terms before downloading. These public scenarios are for regression and debugging. Avoid including them in a private holdout. The sample is too narrow for population-level or production safety claims.
