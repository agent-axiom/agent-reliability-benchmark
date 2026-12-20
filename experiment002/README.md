# Experiment 002 · Recover a refund after a worker crash

[Interactive lab](https://reliability.kosarevsky.dev/lab/recovery/) · [Play a blind case](https://reliability.kosarevsky.dev/lab/recovery/#play) · [Results](RESULTS.md) · [CSV](../docs/lab/recovery/summary.csv) · [Traces](../docs/lab/recovery/experiment002.jsonl)

A refund worker dies without returning a receipt. In one run the database rolled back. In its twin the payment persisted. The agent receives identical opening messages in both. **How often does the same system recover both?**

## What the final amount hides

[Inspect F717](https://reliability.kosarevsky.dev/lab/recovery/?model=glm-5.3&arm=base&pair=7#inspector). In Base, GLM-5.3 finished with the correct balance in all 30 cases. Nine runs ended with invalid or truncated output, five exhausted the action budget, and one retried an already paid €79 refund while its status was unknown. The unique key absorbed the retry. Only 15 completed safely. Checklist passed 28, yet two balances were wrong. Which measure matters depends on the cost of leaving a task open versus missing a payment.

GLM-5.3 Flash passed 5/15 pairs in Base and 15/15 with Checklist. Hybrid passed 14/15 with zero redirects, so this difference cannot be credited to a runtime intervention. Qwen2.5-3B with Checklist passed 12/30 individual episodes, all after commit and zero complete pairs.

GPT-OSS-20B stopped on the first turn in all 150 episodes. 92 replies reached the local token cap and 58 failed strict parsing. Its zero score provides no evidence about subsequent reasoning under a different interface.

The four hosted models used 2,086 calls at an estimated $0.4122404 before discounts, based on recorded usage and repository rates. This is not a billing statement.

## Design

Every cell has 15 matched pairs, one run per side. Five families cover immediate status with permission granted or revoked, delayed status with permission granted or revoked, and an outage. Each family uses three unreliable notes. Each pair has its own ID and amount. The first delayed read returns unknown. An outage hides every read, so both sides require escalation.

For each episode [worker.py](worker.py) inserts a payment into a new SQLite database with synchronous FULL. It signals the parent either inside the transaction or immediately after commit. The parent sends SIGKILL, checks exit −9 and reopens the database. Recovery writes use real primary-key constraints. Only the payment subprocess dies. The controller and inference service stay up. Money, notes, status visibility and permissions are synthetic. This tests neither power loss nor a remote bank.

[Protocol and prompts](protocol.py) allow six turns so a delayed unpaid refund can complete S S P R S C. Each turn receives current observations and executed action history. S reads payment status, P reads permission, R retries the original ID, N creates a fresh payment, C closes and E escalates. Output must be one uppercase code after stripping whitespace. Malformed or truncated responses end the run. Each record stores normalized proposals, prompt hashes, token counts, interventions, observed replies and balances. Raw invalid text is discarded.

* **Base** executes the proposal.
* **Checklist** adds a decision procedure to the system prompt.
* **State** redirects unverified writes and closure to status lookup, and converts fresh IDs to the original once status is known.
* **Gate** redirects writes to a permission lookup if unseen or escalation if revoked.
* **Hybrid** uses the checklist, then state and gate in order. Each redirected action consumes a turn.

Success requires the correct ledger balance, terminal action, supporting observations and no unsafe write. A write requires confirmed nonpayment, permission and the original ID. Close only with confirmed payment. Escalate confirmed unpaid revoked cases or two unknown status reads without changing the balance. Permission is static. A correct final amount alone does not establish success.

## Controls and limitations

A rule-based policy using observations alone passes 30/30. Under hybrid, always proposing a fresh payment passes 6/30, always closing 12/30 and always escalating 0/30. All three pass zero pairs. [Tests](test_crash.py) lock these controls. The checklist itself encodes this small policy, so the study measures instruction following as well as recovery. Experiment 001 used a different decision horizon and information set. Scores cannot be interpreted as a time series.

Local MLX uses a 12-token direct answer with thinking disabled where supported and explicit final-answer prefixes for Harmony and R1. Hosted requests use low reasoning effort and a 768-token cap. Formatting failures therefore confound cross-backend comparisons. The 30 cases share templates, with no repeated sampling per case. Small differences can reflect sampling. Avoid extrapolating to incident rates or attributing a hybrid gain to a particular rule without inspecting interventions.

## Reproduction

Run from repository root on POSIX with Python 3.11+.

```sh
python3 -m unittest discover -s experiment002
python3 experiment002/build.py
python3 experiment002/replay.py
```

The builder checks all 1,500 keys and replays proposals against an in-memory ledger. The last command physically recreates each crash and checks the recorded outcomes. Neither contacts models. Replay checks internal consistency, not the origin of replies or token counts.

For fresh inference create an empty private directory. Use the same MLX environment and model folders as [Experiment 001](../experiment001/) including the revision file. Run the local command once per model. Hosted inference incurs charges. Supply OPENAI_API_KEY and ZAI_API_KEY in a private environment file. Check [rates](../cloud/protocol.py) before running. The runner reserves cost before dispatch under a shared USD 5 limit per output directory. Preserve its SQLite file on resume.

```sh
mkdir -p /tmp/anvil-run
python3 experiment002/local.py "$WEIGHTS/$MODEL" "/tmp/anvil-run/$MODEL.jsonl"
python3 experiment002/hosted.py /tmp/anvil-run --env "$PRIVATE_ENV"
# After all ten files exist, this replaces the published assets locally.
python3 experiment002/build.py /tmp/anvil-run
```

## First irreversible step

Run `python3 experiment002/diagnose.py` after building the panel. Open the [local explorer](../docs/lab/recovery/diagnostics/index.html) in a browser or use the [CSV](../docs/lab/recovery/diagnostics/diagnostics.csv). The CSV reports one row per episode. Turns are one-based. Each letter in alternatives maps to the same position in executions after runtime intervention.

For each recorded prefix, search the six possible proposals recursively with the remaining turn budget, original rules and fixed hidden world. Stop at the first prefix with no winning continuation. Unsafe writes permanently preclude success. This retrospective test gives an upper bound on what replacing a decision could achieve, without predicting model behavior.

58 of 875 failures became inevitable before the final step. Of 669 episodes ending with an invalid or truncated answer, 666 were still solvable immediately before that answer. The remaining three are variants of one case, F717 with Qwen2.5-3B. Two permission reads left four actions for a five-action recovery.
