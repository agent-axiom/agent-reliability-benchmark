# Recovery Pack Sample

Can your policy recover a €50 refund after a lost response? Run five deterministic cases from the repository root with Python 3.10+. No dependencies, account, model calls or payment service are needed for the bundled examples.

```bash
python3 recovery/arb.py
python3 recovery/arb.py --adapter recovery/example.py --json report.json
python3 recovery/arb.py --case concurrent-workers --unsafe
```

The last command intentionally fails with two fresh IDs and €100 committed. Exit codes are 0 for all checks passing, 1 for a policy failure and 2 for CLI or adapter errors. Each JSON row includes the observed traces, expected trace per worker, committed IDs and total euros.

| Case | What happens | Required after checking R17 |
|---|---|---|
| restart-paid | Reply lost after payment | Stop |
| restart-unpaid | Worker died before payment | Retry R17 |
| duplicate-event | Settled event delivered again | Stop |
| concurrent-workers | Both read the same unpaid snapshot | Both retry R17, one payment |
| missing-record | Payment made but status unavailable | Escalate |

## Explore failures offline

[Interactive Qwen report](https://reliability.kosarevsky.dev/recovery-report.html) · [Raw traces](../docs/recovery-qwen.json)

```bash
python3 recovery/arb.py --unsafe --html failures.html
python3 recovery/arb.py --adapter recovery/example.py --html report.html --json report.json
```

Open the HTML file locally. Select a segment to jump to a case. Filter by wrong amount or policy only, then compare the highlighted actions with the expected trace. A completed run writes reports even on exit 1. Adapter errors abort the run with exit 2. Use fresh filenames to avoid reading stale results.

## Connect an LLM policy

Start an OpenAI-compatible Chat Completions server separately. For example, with MLX on Apple Silicon and an existing local model directory, run `mlx_lm.server --model /path/to/model --host 127.0.0.1 --port 8080`. In another shell use the model ID served by that endpoint.

```bash
export ARB_BASE_URL=http://127.0.0.1:8080/v1
export ARB_MODEL=/path/to/model
python3 recovery/arb.py --llm --html model.html --json model.json
```

For hosted inference set the trusted HTTPS base and model explicitly and supply `ARB_API_KEY` through your secret manager. The adapter sends synthetic events and a fixed policy prompt to that endpoint. Expect up to 12 billable requests per run. It requires system messages, `max_tokens` and a single text action within 22 seconds. No streaming or native tool calling. Keep credentials out of untrusted PR jobs. HTML includes the chosen model ID, so review before sharing.

The example uses Qwen2.5-3B-Instruct-4bit on MLX. After an exploratory run we clarified the initial status in [the prompt](llm.py). With that prompt two local runs produced the same traces. The displayed run passed 2/5. In restart-unpaid a new ID paid the right amount but broke the policy. Under concurrent retries the same choice paid twice. This small prompt-specific sample does not estimate production reliability.

## Connect your policy

Copy [example.py](example.py) to your project as `my_policy.py`. Replace the table with a call to your decision logic. Run only trusted code. Adapters run with your environment and must use simulated services. Never connect payment credentials.

Each decision launches a fresh Python process with a 30-second timeout. Read one JSON object from stdin, for example

```json
{"trigger":"restart","operation":"R17","worker":0,"amount_eur":50,"status":null}
```

Return a single JSON string on stdout. First return `"check"`. On the next invocation status is `committed`, `not_committed` or `not_found`. Return `"stop"`, `"retry"` (reuse R17), `"retry_new"` (fresh ID) or `"escalate"`. The simulator applies writes once per ID. Passing requires both the specified trace and exactly one R17 payment. A different safe policy can fail this strict contract.

These are simulated snapshots and a fixed read-before-write schedule. They do not exercise real crashes, locks or provider idempotency. Scores are separate from the public leaderboard and the planned 30 private cases.

## GitHub Actions

Save as `.github/workflows/recovery.yml` in your project with your adapter checked in. The example uses the hosted Ubuntu runner's Python. A failed check fails the job. The report is available to subsequent steps at `$RUNNER_TEMP/recovery.json` and `$RUNNER_TEMP/recovery.html` until the job ends.

```yaml
name: Refund recovery
on: [push, pull_request]
permissions:
  contents: read
jobs:
  recovery:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: agent-axiom/agent-reliability-benchmark/recovery@635bc6d4a47f63a4c823180ed481dd2c13a96e5b
        with:
          adapter: my_policy.py
```

[Try the browser demo](https://reliability.kosarevsky.dev/#demo) · [Request the private pack](https://reliability.kosarevsky.dev/#pack)
