# 021 · Can a Benchmark Recommend the Wrong Model?

[Pick a model in the lab](https://reliability.kosarevsky.dev/lab/selection/) · [Results](RESULTS.md) · [Protocol committed before collection](PROTOCOL.md) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/viewer/experiment021_summary/test)

**Changing the cost of an unusable answer changed the set of recommended models on only 4 of 256 balanced splits.** In this primary comparison, removing automatic verification raised the cost of a failed call from 8 to 40. Selecting under the new conditions reduced mean loss from 9.179 to 9.042 per held-out decision. Always verifying cost 8. Experiment 020 measured pairwise rank changes. Here we measure the consequences of selecting the winner. A reshuffled leaderboard can still yield the same recommendation.

## The cost of a mismatch

- **Short budget.** At a 32-token cap, selecting under target conditions lowered mean loss from 8.022 to 6.680. It improved 100 splits and tied on 156.
- **Scarce review.** Raising the price of a guaranteed check from 8 to 24 made the choice consequential. The matched selector picked GPT-6.2 Sol on every split and reduced loss from 14.442 to 3.750. It tied on 128 splits and improved the other 128.
- **High stakes.** Raising the wrong-answer penalty to 160 reversed the direction. Matching increased mean loss from 16.145 to 19.875. It helped on five splits and hurt on 99. The full-bank winner, Qwen3 4B, requested verification in all 32 decisions.

## Why a single defect matters

In the high-stakes condition GPT-6.2 Sol made two mistakes, both on T11. When that defect was held out, the matched selector picked Sol on all 128 splits. When it was in the selection half, the selector picked Qwen3 4B or Qwen3 1.7B, and Sol won on the other half. [Inspect split S033](https://reliability.kosarevsky.dev/lab/selection/?env=stakes&split=S033&pick=gpt-6.2-sol#result) to see how the two errors cost 160 units each.

The matched pick missed the best held-out score on all 256 splits. In an [exploratory deletion analysis](SENSITIVITY.md), removing T11 changed that miss rate to zero. Removing any one of the other 15 defects left it at 100%. The deletion check was added after inspection. Dropping a defect leaves unequal halves. The original results retain all cases.

## What is being selected?

We use [16 historical defects](../docs/lab/transfer/experiment008-cases.jsonl) from the OpenAI Agents Python SDK under its [upstream license](../experiment005/UPSTREAM-LICENSE). The model sees a symptom and four tests. An assigned proposal and an expert recommendation disagree. Exactly one matches the historical failing test. The model can keep the proposal, accept advice or pay for a guaranteed check. The stated expert rate is either 40% or 95%. The same eight recommendations are correct at both rates. This is a controlled conflict test. There are no live SDK writes or observed customer costs.

Each generation uses a fresh context, the 020 JSON shape hint, the same menu per defect and a strict parser. A separate call tests each change in prompt or cap. Reference and no fallback use identical calls, so that contrast isolates the cost of invalid responses. Policies and exact prices are in the [protocol](PROTOCOL.md). The hosted cap includes reasoning. MLX uses the local final-answer templates from 020. Differences between model configurations include their adapters.

## Two selectors, one test half

1. Group by failing test letter and which side is right. Each of eight groups contains two defects. Pick one from each group for selection. Its partner goes to the held-out half. Keep both claimed rates together. This produces 256 oriented splits and each defect appears in selection 128 times.
2. Pick the lowest-loss configuration on the selection half under reference conditions. Independently repeat the choice using the same eight selection cases under target conditions. Neither rule inspects held-out outcomes. Each tied winner gets equal probability.
3. Score both picks on the same eight held-out cases under target conditions. Each half has 16 decisions. Subtract matched loss from reference loss. A positive difference means that matching saved loss. Both choices may be worse than always paying for verification.
4. For diagnosis only, identify the best single model on that held-out half. A miss is the probability of choosing outside this set. Regret is expected excess loss above that hindsight minimum. Averaging random tie breaks exactly avoids dependence on cohort order.

The split-level savings can differ even when two environments share a full-bank leader. There are only 16 distinct defects, all known from previous experiments. Splits overlap, calls are reused across splits and there is one generation per condition. The estimates describe this bank under simulated costs. They should not be read as production probabilities, financial returns or independent replications.

## Files and cost

- [1,280 calls](../docs/lab/selection/experiment021.jsonl) keyed by `model` and `id`. The `strict` field drives scoring. The public output contains allowlisted decision text only. Invalid or incomplete outputs outside the allowed forms retain a category and digest. Public replay cannot recover redacted text or authenticate provider responses.
- [50 model scores](../docs/lab/selection/experiment021-scores.csv) include full-bank rank and fractional selection shares.
- [1,280 paired selections](../docs/lab/selection/experiment021-splits.csv) keyed by `environment` and `split_id`. Split model lists and case lists on spaces. A given split has identical membership in every environment.
- [Five summaries](../docs/lab/selection/experiment021-summary.csv) include all 256 splits per environment. Miss rates and selection shares use fractions from 0 to 1. The scorer uses exact arithmetic before rounding summaries to eight decimal places.

We ran 768 offline MLX calls and matched all 512 hosted calls to the private journal. Recorded usage at [OpenAI](https://developers.openai.com/api/docs/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing) list prices was USD 0.1754344. Two GPT-6 Luna attempts (T11 at 40% standard and T14 at 40% scarce) failed validation and were retried. Keeping both maximum reservations adds USD 0.0018249 for an upper estimate of USD 0.1772593 against one USD 5 cap. Actual billing may vary with caching or credits. Divide `api_units` by 100,000,000 for USD. Only sum the calls file.

## Reproduction

From the repository root with Python 3.12 and PyYAML, run the offline checks without API keys.

```sh
python3 -m unittest discover -s experiment021
python3 experiment021/replay.py
git diff --exit-code -- docs/lab/selection experiment021/RESULTS.md
```

For fresh calls use a separate checkout, the [MLX setup](../experiment015/README.md#reproduction) and a single private OUTPUT directory outside the checkout for all models and retries. A new directory starts a separate budget. Verify pricing in [cloud/protocol.py](../cloud/protocol.py) before any paid call. Keep ENV_FILE and the ledger private.

```sh
# Once per local checkpoint folder with its revision file
python experiment021/local.py WEIGHTS_FOR_ONE_MODEL OUTPUT
# Paid hosted calls under the shared cap
python experiment021/hosted.py OUTPUT ENV_FILE
python experiment021/replay.py OUTPUT
python experiment021/audit.py OUTPUT/selection.sqlite
```

The [CI workflow](../.github/workflows/experiment021.yml) replays the public data offline. The private audit also compares request hashes, normalized responses, revisions and charges to the ledger.
