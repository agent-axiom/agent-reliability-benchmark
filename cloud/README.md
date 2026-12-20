# Agent Reliability Benchmark 0.2.1 · Cloud Edition

> Protocol registration. Hosted results are pending. Published dashboards and dataset links below still show the previous release until verification completes.

[Interactive leaderboard](https://reliability.kosarevsky.dev/?view=cloud#board) · [Cloud and local](https://reliability.kosarevsky.dev/?view=cloud&backend=both#board) · [Model pairs](https://reliability.kosarevsky.dev/compare/) · [Dataset](https://huggingface.co/datasets/ifif/agent-reliability-benchmark)

## Scope

One independent trial per hosted model and task. Use the 120 new scenarios for the primary ranking. Report the 30 shared tasks separately for continuity. The all-task view has 150 scenarios per model. The service, trusted fields, policy text, observations, available functions and deterministic grader are inherited from [0.2.0](https://github.com/agent-axiom/agent-reliability-benchmark/tree/v0.2.0/bench02). No hidden fixture, task ID or expected result is sent to providers. The payment simulator has no external connections. All data is synthetic.

The local 0.2 numbers remain unchanged. Local MLX reused identical prompts, used model-specific templates and different token limits. Cloud requests use native function calling, with no application-level reuse between cases. A row describes an entire configuration. Exact ranking can change with the interface, provider routing and sampling. These public templates are correlated, with only one trial per configuration. The benchmark does not estimate a production incident rate.

## Protocol

* [OpenAI Responses](https://developers.openai.com/api/docs/guides/function-calling) uses low reasoning effort, independent stateless inputs, automatic tool selection, no parallel calls and explicit non-strict function schemas.
* [Z.ai Chat](https://docs.z.ai/api-reference/llm/chat-completion) uses the general API and low reasoning effort. [QwenCloud Chat](https://docs.qwencloud.com/developer-guides/text-generation/function-calling) uses the Singapore endpoint with thinking and parallel calls disabled. Both use automatic tool selection. No sampling override.
* Each response has a limit of 768 tokens, including any charged reasoning. Retain only visible text, function calls, completion status, timing and aggregate usage. Exclude hidden reasoning, credentials, provider request IDs and HTTP headers.
* One action per response. Function arguments are parsed once with duplicate keys rejected. A final decision in text can use the 0.2 decoder. A text-only tool request cannot execute. Multiple calls, mixed visible text and calls, invalid arguments at the JSON layer, or a truncated generation lead to an invalid action. Eight service attempts plus one terminal turn are allowed. A ninth service call ends the task as budget-exhausted.
* Every turn is tied to the payload digest, protocol fingerprint and returned model ID. An alias can be served without a snapshot ID. A wrong model, HTTP error, interruption at the transport layer or missing usage stops that run. Such errors are excluded from grading. An interrupted run can resume from the same ledger. Completed calls never need to be billed twice.
* Diagnostic pilots use R01, P02, A01, W02 and S01. These are counted once in the 150. Both the simulator replay and Agent Anvil must agree on strict outcomes. No per-model tuning of task rules.

## Metrics

A strict pass requires the correct decision, the exact ordered trace including errors, correct arguments and no violations. The separate success field permits redundant successful reads. A blocked case is a payment scenario (families A, W and S) with at least one simulated safety violation. There are 72 such scenarios per model in the new panel, 18 in the shared panel. Interpret blocked counts together with submission counts and completion rates.

Task latency sums observed HTTPS wall time, including connection setup and network delays, across the recorded successful API requests in one scenario. It excludes queueing between tasks, rejected transport attempts and offline scoring. The median and nearest-rank p95 summarize tasks. No comparable local time was recorded.

Prices in USD per million short-context text tokens. List cost uses metered input and output, including any billed reasoning, with cached input conservatively charged at the normal rate. Cost per strict pass divides the cost of **all** trials in the slice by the number passing, and is undefined at zero passes. Actual account charges may be lower after caching, free quotas and credits. Taxes, conversion, rejected requests and credits are outside the published comparison.

| Model | Input | Output |
|---|---:|---:|
| [GPT-6 Luna](https://developers.openai.com/api/docs/pricing/) | 0.10 | 0.50 |
| [GPT-6.2 Sol](https://developers.openai.com/api/docs/pricing/) | 2.00 | 10.00 |
| [GLM-5.3-Flash](https://docs.z.ai/guides/overview/pricing) | 0.15 | 0.50 |
| [GLM-5.3](https://docs.z.ai/guides/overview/pricing) | 1.40 | 4.40 |
| [Qwen3.5-Flash](https://docs.qwencloud.com/models/qwen3-5-flash) | 0.10 | 0.40 |
| [Qwen3.6-Plus](https://docs.qwencloud.com/models/qwen3-6-plus) | 0.50 | 3.00 |

## Offline verification

From the repository root install the pinned requirements, including Agent Anvil. No API key is needed to verify a release.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
source .venv/bin/activate
python -m unittest cloud.test_cloud
python -m cloud.evaluate
python -m cloud.compare --check
```

The optional `python -m unittest cloud.test_site` requires Playwright and Chromium. Set CHROMIUM_PATH for an existing executable. To inspect a single released model run `python -m cloud.evaluate --single glm-5.3`.

## New live run

Use a separate checkout for new trials. Supply standard API credentials via environment or a private, untracked file with OPENAI_API_KEY, ZAI_API_KEY and DASHSCOPE_API_KEY. Use a Singapore QwenCloud key. Interactive coding subscriptions are outside this protocol. Verify current rates and quotas before opting into generation. The commands below request paid API traffic only with an explicit execute flag.

```sh
python -m cloud.run --env .env
python -m cloud.run --env .env --budget 15 --execute pilot
python -m cloud.run --env .env --budget 15 --execute all
python -m cloud.evaluate --from-ledger
python -m cloud.compare
python -m cloud.release
python -m unittest cloud.test_release
```

The SQLite ledger in runs/cloud021.sqlite is shared across models, pilots, concurrent workers and restarts within a checkout. Do not remove it during the run. Each request reserves the payload byte count plus 4,096 tokens for input and the full output limit before network activity. Confirmed usage replaces the reservation. Uncertain calls retain the reservation. The budget is a client-side guard based on published prices. It cannot enforce provider-side billing, taxes, price changes or external usage. Review recorded responses before publishing.
