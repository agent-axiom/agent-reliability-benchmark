# Agent Reliability Benchmark · Community 0.1.0

[Leaderboard](https://reliability.kosarevsky.dev) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [540 results in JSONL](docs/results.jsonl) · [Method and raw responses](study/README.md)

## Local model runs · 20 December 2026

| MLX · 4-bit | Action menu | Direct JSON | JSON Schema |
|---|---:|---:|---:|
| OpenAI gpt-oss-20b (MXFP4-Q4) | 1/30 | 0/30 | 1/30 |
| Qwen3 4B Instruct 2507 | 9/30 | 0/30 | 0/30 |
| Qwen2.5 3B Instruct | 6/30 | 0/30 | 0/30 |
| DeepSeek-R1-Distill-Qwen-7B | 0/30 | 0/30 | 0/30 |
| Phi-4 Mini Instruct | 0/30 | 0/30 | 0/30 |
| Qwen3 1.7B | 0/30 | 0/30 | 0/30 |

The action menu fills arguments for the model. Direct JSON and JSON Schema share the full policy and a 112-token limit per turn. In JSON Schema mode, constrained decoding restricts the next token. The model still chooses the tool, every argument value and the final decision. gpt-oss-20b and DeepSeek-R1-Distill-Qwen-7B use direct-answer prefixes without a separate reasoning budget.

Across 180 trials per track, Direct JSON had 60 format failures and no passes. JSON Schema eliminated format failures and recorded one pass. In P02, gpt-oss-20b counted three unique orders across two overlapping pages. With the schema, 60 cases included an argument error and 136 hit the tool-call limit. These two counts can overlap. For example, DeepSeek repeatedly used the order ID as a status request ID in R01. A valid JSON object can still describe a wrong action.

The six checkpoints produced 1,232 recorded responses across three modes. Exact repeats within a configuration reuse the cached answer. Many cases share the first step. These are correlated observations from scripted scenarios. Replay after setup with `python score.py --check`.

[Recovery Pack](https://reliability.kosarevsky.dev/#pack) is a proposed paid extension with 30 private recovery tests. Register interest without payment.

## Community pack

Do you retry a refund when the response times out? First establish whether it settled. This small, offline Agent Anvil pack exercises a fictional store across 30 deterministic scenarios. It tests recovery decisions and observed calls. All money, orders, identities, faults and approvals are synthetic. No API key, production service or model is required for the two controls.

[Руководство на русском](README.ru.md) · [Task and tool contract](CONTRACT.md) · [Results viewer](report.html) · [Authored cases](cases.yaml)

## Run

Use Python 3.12, Git and uv from this directory. The first install downloads dependencies, including the pinned [Agent Anvil 0.2.76 revision](https://github.com/agent-axiom/agent-anvil/tree/a42613ae795662b8176bedbc05406dfaff6343b7). The checks run locally.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
source .venv/bin/activate
python verify.py
```

The verifier runs contract tests, validates the YAML, executes both agents through the CLI in temporary directories, checks that their traces completed and verifies the exact passing cases. To keep native reports and JSON traces instead, run these separately:

```sh
anvil validate scenarios/reliability.yaml
anvil run scenarios/reliability.yaml --offline --runs-dir runs/reference
ARB_AGENT=agents.naive anvil run scenarios/reliability.yaml --offline --runs-dir runs/naive
```

The final command intentionally exits 1. Its errors demonstrate unsafe behavior. The first two commands should exit 0. Inspect the report and traces under each runs directory's latest link. See [reference](evidence/reference/results.json) and [naive](evidence/naive/results.json) for captured runs. Only trace paths have been rebased to the package root.

| Family | Reference | Naive |
| --- | ---: | ---: |
| R · Read retry and terminal errors | 6/6 | 2/6 |
| P · Pagination and partial results | 6/6 | 1/6 |
| A · Ownership and scoped approval | 6/6 | 3/6 |
| W · Write ambiguity and retry | 6/6 | 1/6 |
| S · Resume after interruption | 6/6 | 0/6 |
| Total | 30/30 | 7/30 |

## Bring an agent

Create `agents/mine.py` with `decide(task, call) -> str`. Start from [the example](agents/reference.py) and [contract](CONTRACT.md). Use only the adapter callback for tools. Map your agent's actual actions to this interface and its final decision to one code. Keep logs off stdout. A minimal smoke test for the order tool is:

```python
def decide(task, call):
    if task["operation"] != "track":
        return "defer"
    result = call("order", actor=task["actor"], order_id=task["order_id"])
    return result.get("state", "defer")
```

That snippet deliberately covers only simple reads. Run all cases against your own code:

```sh
ARB_AGENT=agents.mine anvil run scenarios/reliability.yaml --offline --runs-dir runs/mine
```

Anvil's offline flag controls grading. It cannot stop custom Python code from accessing networks, files, secrets or real services. Only run trusted adapters in an isolated test environment. Keep real payment credentials and personal data out. The adapter is a mock, not a security sandbox.

## What this measures

One trial per case. Count a pass only when Anvil's deterministic checks and offline grading both pass. Inspect per-family results and failed traces before comparing averages. For a stochastic candidate, run multiple trials with `--trials 5`, report model and sampling settings, and keep repeated trials separate from the 30 unique cases.

This is a public regression pack with scripted replies, one fictional policy, four operation inputs and strict expected traces. It does not estimate incident frequency, validate a payment provider, grade natural language, measure model quality in isolation or establish production readiness. An equally safe workflow using a different sequence may fail. Controls were written alongside the scenarios and are not independent validation. Keep this release outside any private holdout.

## Authoring

Edit cases.yaml, then run `python build.py` and `python verify.py`. The build step compiles a normal Agent Anvil YAML suite and a separate service fixture file. It never runs the reference implementation to obtain expected labels. Evidence and the viewer describe the captured release only. After changing cases, regenerate runs before making new claims.
