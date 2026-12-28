# Experiment 022 · How Many Tests Are Enough?

[Interactive lab](https://reliability.kosarevsky.dev/lab/sample-size/) · [Frozen protocol](PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment022/test) · [Published files](../docs/lab/sample-size/)

**No tested size met the 90% target in the primary run.** Across 4,096 overlapping splits, 32 selection tests put the pick within one answer of the best model on a separate set of 32 questions 86.74% of the time. With 96 selection tests that rate was 84.51%. Matching the best score exactly fell from 49.88% to 46.42%. Treat 32 as the high point in this sample. The two rates do not establish that adding tests causes worse selection.

With rotated menus throughout, the first sustained crossing was 48 tests. Rotating only on evaluation moved it to 64. The threshold depends on presentation and completion noise. No condition sustained 90% for exact score matching. The task is close to saturated for the leading models. On original questions, just two answers separate three hosted stacks.

**Where the choice reversed.** Leave out Pydantic AI. GPT-6 Luna wins 95/96 to GPT-6.2 Sol’s 94/96. On Pydantic AI, Luna scores 30/32 while Sol and GLM-5.3 Flash both score 32/32. Luna chose another test on D051 and hit the token cap on D054. A fixed bank makes the two sides dependent. For example, placing those misses on the holdout removes them from the selection scores. The same mechanism helps explain why fixed policies can do well here.

**Practical use.** For screening, compare 16 to 32 balanced questions and keep close contenders. Before naming a winner, use new project-specific examples and repeat the prompts. The experiment measures how a selector behaves on this bank. It does not estimate the suite size needed for real-world agent safety.

## What changed with more tests?

Each cell uses 4,096 overlapping splits. Near means at most one answer behind the best on 32 held-out questions. Exact includes ties for best on those questions. A tie in selection divides the pick evenly. Shift rotates the order only on the holdout.

| Tests | Near | Exact | Tied selection | Mean gap (pp) | Shift near | Rotated near |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | 68.25% | 39.64% | 96.14% | 6.826 | 65.41% | 64.22% |
| 8 | 78.38% | 45.57% | 86.57% | 3.201 | 76.54% | 74.64% |
| 16 | 83.93% | 48.88% | 69.14% | 2.291 | 83.78% | 82.08% |
| 32 | 86.74% | 49.88% | 51.17% | 2.054 | 88.19% | 89.26% |
| 48 | 86.63% | 48.86% | 42.33% | 2.063 | 89.66% | 92.63% |
| 64 | 86.34% | 47.14% | 38.23% | 2.121 | 90.65% | 94.00% |
| 80 | 85.50% | 45.80% | 34.89% | 2.193 | 91.32% | 94.35% |
| 96 | 84.51% | 46.42% | 31.13% | 2.206 | 91.61% | 94.23% |

Uniform selection among ten stacks comes within one answer 30.31% of the time on the original menus. Uniformly guessing a test scores 25% accuracy. A lexical rule matching distinct words with equal credit for ties scores 56.12%. Those last two baselines measure individual answers, a different denominator.

### Fresh model calls

Original and rotated each have 128 questions. Both counts how many were right in both orders. Changed compares the selected test identities. No response was regenerated for giving a wrong or invalid answer.

| Model | Original | Rotated | Both | Changed | Invalid / 256 | API USD |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | 125 | 127 | 125 | 3 | 2 | 0.0102795 |
| gpt-6.2-sol | 126 | 126 | 125 | 3 | 0 | 0.0775600 |
| glm-5.3-flash | 124 | 123 | 122 | 3 | 0 | 0.0059122 |
| glm-5.3 | 119 | 117 | 113 | 12 | 4 | 0.0666004 |
| Qwen2.5-3B-Instruct-4bit | 78 | 73 | 47 | 74 | 0 | 0.0000000 |
| Qwen3-4B-Instruct-2507-4bit | 95 | 104 | 76 | 47 | 0 | 0.0000000 |
| Qwen3-1.7B-4bit | 34 | 34 | 2 | 126 | 0 | 0.0000000 |
| Phi-4-mini-instruct-4bit | 67 | 71 | 32 | 93 | 0 | 0.0000000 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 57 | 56 | 26 | 89 | 0 | 0.0000000 |
| gpt-oss-20b-MXFP4-Q4 | 47 | 43 | 15 | 102 | 0 | 0.0000000 |

All 1,024 hosted requests matched the private ledger. No retries or uncertain charges. Recorded token usage at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list prices totals **USD 0.1603521** against one USD 5 cap. Actual invoices may reflect discounts or credits. The other 1,536 calls ran locally. Costs exclude local hardware and energy. Sum `api_units` from the calls file alone and divide by 100,000,000.

### Omit one project entirely

Each row uses the original order and just one held-out project. Under a tie, the gap is averaged over the selected models.

| Held out | Selected on 96 | Best on 32 | Mean gap (pp) |
| --- | --- | --- | --- |
| openai/openai-agents-python | gpt-6.2-sol | gpt-6-luna | 3.125 |
| pydantic/pydantic-ai | gpt-6-luna | gpt-6.2-sol, glm-5.3-flash | 6.250 |
| langchain-ai/langgraph | gpt-6.2-sol | gpt-6-luna, gpt-6.2-sol, glm-5.3-flash | 0.000 |
| agno-agi/agno | gpt-6.2-sol, glm-5.3-flash | gpt-6-luna, gpt-6.2-sol, glm-5.3 | 3.125 |

### Can a fixed model do as well?

This diagnostic was added after seeing the first cloud scores. Always pick the same model and reuse the same holdouts. These are ten separate policies. Choosing the strongest row retrospectively would use the evaluation data. Run `python3 experiment022/baseline.py` to reproduce.

| Always choose | Near | Exact | Rotated near | Rotated exact |
|---|---:|---:|---:|---:|
| gpt-6-luna | 89.45% | 56.32% | 100.00% | 83.45% |
| gpt-6.2-sol | 98.12% | 73.00% | 94.26% | 62.84% |
| glm-5.3-flash | 82.28% | 39.48% | 67.11% | 23.10% |
| glm-5.3 | 33.23% | 5.74% | 24.07% | 8.47% |
| Qwen2.5-3B-Instruct-4bit | 0.00% | 0.00% | 0.00% | 0.00% |
| Qwen3-4B-Instruct-2507-4bit | 0.05% | 0.00% | 0.05% | 0.00% |
| Qwen3-1.7B-4bit | 0.00% | 0.00% | 0.00% | 0.00% |
| Phi-4-mini-instruct-4bit | 0.00% | 0.00% | 0.00% | 0.00% |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0.00% | 0.00% | 0.00% | 0.00% |
| gpt-oss-20b-MXFP4-Q4 | 0.00% | 0.00% | 0.00% | 0.00% |

## Reproduce without model access

From the repository root with Python 3.12, run the following commands. The replay uses only the standard library and regenerates all three derived tables. It checks every prompt, identifier, answer, score and cost against the release contract. No credentials or network access are needed.

```sh
python3 -m unittest discover -s experiment022
python3 experiment022/replay.py
git diff --exit-code -- docs/lab/sample-size
```

The [case bank](../docs/lab/sample-size/experiment022-cases.jsonl) and protocol were frozen locally in [02f3a65](https://github.com/agent-axiom/agent-reliability-benchmark/commit/02f3a65deea47162f9eca65969f788bf8b8f4aa8) before inference. For the optional provenance check, put the four Git histories under SOURCE_DIR using their repository basenames. They must contain both the fix and its parent. Working trees are unnecessary. The checker reads diffs and parses test source with the Python AST without executing upstream modules.

```sh
python3 experiment022/sources.py SOURCE_DIR
```

| Repository | History tip during collection | Upstream license |
|---|---|---|
| [agno](https://github.com/agno-agi/agno) | [4028a119b2](https://github.com/agno-agi/agno/commit/4028a119b2e581e63675b65bf3155d2cf259ec27) | [LICENSE](https://github.com/agno-agi/agno/blob/4028a119b2e581e63675b65bf3155d2cf259ec27/LICENSE) |
| [langgraph](https://github.com/langchain-ai/langgraph) | [b792412387](https://github.com/langchain-ai/langgraph/commit/b792412387b682fae4e5468f39e197d6bafccd52) | [LICENSE](https://github.com/langchain-ai/langgraph/blob/b792412387b682fae4e5468f39e197d6bafccd52/LICENSE) |
| [openai-agents-python](https://github.com/openai/openai-agents-python) | [d5880694c1](https://github.com/openai/openai-agents-python/commit/d5880694c1e9abc9879ed9c833ac7908950a34e1) | [LICENSE](https://github.com/openai/openai-agents-python/blob/d5880694c1e9abc9879ed9c833ac7908950a34e1/LICENSE) |
| [pydantic-ai](https://github.com/pydantic/pydantic-ai) | [acfda1caa3](https://github.com/pydantic/pydantic-ai/commit/acfda1caa3efda744518c9516f0e7711e2729efd) | [LICENSE](https://github.com/pydantic/pydantic-ai/blob/acfda1caa3efda744518c9516f0e7711e2729efd/LICENSE) |

**Scope.** The PR links and file locations let readers inspect individual claims. The symptoms are hand-written from the fixes. This is a curated, recent, nonrandom set of Python projects. The target is the test added in the patch. Unlike the earlier failing-test tasks we do not infer a before/after execution result. Three other tests from the same project are distractors. A shared menu appears four times with different symptoms and shuffled positions. Each block is kept entirely outside or inside the holdout. The model selection procedure only sees correctness on the selection prefix.

## Read the files

All five files use JSON Lines. Hugging Face uses split `test` throughout. Framework counts, hit counts, and model arrays are in the order of the published score rows where applicable.

| Configuration | Rows | Unit |
|---|---:|---|
| `experiment022_cases` | 128 | One question, block, choices and Git provenance per `id` |
| `experiment022` | 2,560 | Join `case_id` to the case bank. Includes serialized prompt, output, prediction, usage and correctness for one model and order |
| `experiment022_scores` | 10 | Counts on 128 originals and 128 rotations, changed predictions and invalid outputs |
| `experiment022_curves` | 24 | Eight sizes by three order conditions. Rates are fractions, regret is in percentage points |
| `experiment022_transfer` | 12 | Four omitted frameworks by three conditions, with selection and held-out hit counts |

`original` uses original menus for selection and evaluation. `shift` changes the order only at evaluation. `rotated` uses the new order throughout. `near` allows one miss relative to the best on the holdout. `exact` allows none. `uniform` is the near rate from choosing a random model. `pick_share` averages selection weights after sharing ties. `changed` compares test names including an empty prediction for invalid responses. A changed prediction may reflect decoding noise. `both` counts defects answered correctly under both orders.

## Fresh collection

This step can incur charges. Use the [MLX setup](../experiment015/README.md#reproduction). In a separate checkout create one private OUTPUT directory outside the repository. Keep it across all attempts, including resumes. Use the exact local checkpoint directories and revision files in [design.py](design.py). The hosted runner uses OPENAI_API_KEY and ZAI_API_KEY from a private ENV_FILE. Check [rates](../cloud/protocol.py) before running. All hosted requests share one SQLite ledger with a $5 cap. Changing the output directory resets the budget. Stop if a provider changes its revision or pricing.

```sh
python experiment022/hosted.py OUTPUT ENV_FILE
# Repeat once per local checkpoint
python experiment022/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# Replaces the release in the separate checkout
python experiment022/replay.py OUTPUT
python experiment022/audit.py OUTPUT/size.sqlite
```

The journal check matches every hosted prompt digest and recorded response, checks token costs and accounts for unconfirmed attempts. The private ledger and credentials are excluded from the release.
