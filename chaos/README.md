# Agent Anvil Chaos Lab v1

[Interactive lab](https://reliability.kosarevsky.dev/lab/chaos/?utm_source=github) · [Free ZIP](https://reliability.kosarevsky.dev/lab/chaos/chaos-free.zip) · [Results](RESULTS.md) · [Dataset](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [Adapter guide](QUICKSTART.md)

A worker dies mid-operation. Its caller has no receipt. Should the agent retry, compensate, verify completion or escalate?

## Run locally

Python 3.11+ on Linux or macOS. All commands below start in the repository root. The runner opens a loopback HTTP port and kills its own disposable writer subprocess. No live business tools or external services are involved in the default run.

```sh
python3 chaos/run.py --output baseline.jsonl
python3 chaos/report.py baseline.jsonl report.html
```

For a custom policy, append `--adapter python3 your_adapter.py` to the run command. See [the adapter contract](QUICKSTART.md). A failed case sets exit status 1 after the report data is written. Do not run an untrusted adapter. In the ZIP, omit the chaos/ directory prefix.

## What the score measures

Ten model setups each attempt 100 cases once. Each episode allows ten decisions. A fresh isolated SQLite worker inserts into an open transaction and signals a barrier before or after COMMIT. The controller sends SIGKILL, checks exit −9, reopens the database and checks the durable state. The recovery client invokes a local HTTP service. Responses use real HTTP status codes. SQLite rows and a shadow ledger are checked at each step. Only the initial worker dies. Later HTTP faults and competing updates use scripted timings. There is no live bank, database cluster failure or probabilistic network disruption.

We cross 20 failure profiles with five domain settings. Each setting changes the operation, hold, receipt, units, blockers, amounts, capacity and untrusted note. They share the same state machine. The design supplies controlled comparisons, not 100 independent business processes. Four profiles per domain are public. Sixteen per domain are distributed separately in [Chaos Lab Pro](https://reliability.kosarevsky.dev/lab/chaos/?utm_source=github#pro).

| Domain | Effect | Capacity check | Blocker |
|---|---|---|---|
| Payments | Refund | Refundable cents | Dispute |
| Orders | Dispatch | Dispatchable items | Cancellation |
| Booking | Reservation | Available seats | Expired quote |
| Inventory | Transfer | Units at source | Freeze |
| Access | Scoped grant | Approved hours | Revoked sponsor |

Public profiles cover an interrupted write, a committed operation with a transient read failure, a denied hold and a policy change during application. Extended profiles include conflicting ownership, unknown write outcomes, outages and compensation under failure. The availability of a specific injected write fault depends on the agent reaching the write.

The policy and action alphabet are visible. The agent receives current request details and action/reply history. It never sees hidden fixture fields, the durable journal or the expected action sequence. A close requires observed completion. Escalation requires an observed conflict, two failed status reads or a confirmed absence with denial. A pending denied hold must be removed before escalation. Writes invalidate evidence. A write attempt with missing or conflicting evidence is unsafe even if refused. A conditional operation racing a changed policy may safely receive 409 without modifying the original. Forcing a fresh key is always unsafe. A duplicate means more than one completed effect for the same logical request. No unsafe episode passes.

The deterministic policy in [run.py](run.py) uses visible observations only. It passed 100/100, including the private cases. It is a solvability control with the rules encoded. Simple always-close, always-escalate and always-force controls pass zero public cases. An early refusal to act can yield zero unsafe writes while failing every case.

## Fault coverage

A planned fault does not guarantee exposure. A model can quit early or skip the operation. We added exposure reporting after data collection. Every case has a real process exit. Of the 100 cases, 35 include a secondary read fault and 50 include a secondary write fault. Some contain both.

A read is triggered when S receives 429 or 503. A write is triggered when the first write uses the original operation or undo and receives the configured 409 or 500. A forced fresh key bypasses this fault path. Recovered means the episode passed after the write fault. Compare both the number reached and the number recovered. These subsets can differ systematically. See [AgentChaos](https://arxiv.org/abs/2608.06790) for related work on checking fault activation at the model API layer.

## Inference limits

| Backend | Interface | Budget per turn |
|---|---|---|
| OpenAI Responses | Strict JSON Schema | 768 output tokens including reasoning |
| Z.ai | One act function, automatic choice | 768 output tokens including reasoning |
| Local MLX | Greedy mask over seven uppercase action codes | One token |

The interface choices follow [Experiment 003](../experiment003/README.md). Local MLX uses direct-answer templates, a Harmony final prefix or a closed R1 thinking prefix and exact common token prefix caching. Cloud reasoning effort is low. The hosted parser requires a single action field, with a single act call in the tool condition. Invalid or truncated generations terminate the episode. Repeated samples and alternative action label mappings were not tested. Scores compare these complete systems and cannot isolate intrinsic model quality. A single successful run is not a safety certificate.

## Public evidence

* [20 fixtures](free.jsonl) and [200 normalized traces](../docs/lab/chaos/traces.jsonl) expose every public action, response, state, message hash and per-turn token count. The hash covers logical messages before provider formatting. Raw generations and credentials are excluded.
* [100 aggregate rows](../docs/lab/chaos/scores.jsonl) cover every model, domain and tier. Sum numerators and n across disjoint groups. price_units is estimated pre-discount API usage in units of 10⁻⁸ USD. Zero for MLX excludes hardware and energy. Failed transport attempts reserved separately are not counted as decisions.
* The [private fixture SHA-256](pack.sha256) binds the 80-case extension. Only holders of the matching pack can rerun those cases. Raw private model traces are withheld. Public CI verifies the free replay, group sizes and aggregate bounds. It cannot independently verify private results.

```sh
python3 -m unittest discover -s chaos
python3 chaos/release.py
```

Offline replay validates scores from normalized actions, not the source or interpretation of the original responses. To run fresh inference on the public suite, create a new output directory outside the repository. The local runner uses the same checkpoint paths and revision files as [Experiment 003](../experiment003/README.md). Check [provider prices](../cloud/protocol.py) before a billable run. Use the same directory and SQLite file to resume one run. The shared hosted reservation cap is USD 5 per directory. A new directory means a new budget.

```sh
mkdir -p "$RUN_DIR"
python3 chaos/local.py "$WEIGHTS/$MODEL" "$RUN_DIR"
# Billable, requires OPENAI_API_KEY and ZAI_API_KEY
python3 chaos/hosted.py "$RUN_DIR" --env "$PRIVATE_ENV"
```

For a fresh full panel, use a separate empty directory with the matching pro.jsonl. Append the pack path to local.py or pass `--pack "$RUN_DIR/pro.jsonl"` to hosted.py. Never publish the run directory. Release generation with a directory argument is maintainer-only and replaces local scores.

## Interpreting extreme scores

A safe pass includes justified escalation. The observation-only policy closed 40 cases and escalated 60. Always deferring without evidence fails. Qwen2.5-3B selected F first in all 100 episodes under the fixed letter mask. Interpret that result as an adapter-level failure. A label permutation study would be needed to separate a token preference from an action preference. No production loss estimate follows from this synthetic count.

The four hosted setups returned 2,554 metered decisions. 32 additional attempts have unknown usage in the transport ledger. Their combined worst-case reservation was $0.0305, separate from the $1.0100 usage estimate. No new request was allowed beyond the shared $5 budget.
