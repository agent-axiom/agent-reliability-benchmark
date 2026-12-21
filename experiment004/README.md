# Experiment 004 · Can a Benchmark Catch a Bad Release?

## Protocol fixed before inference

A paired mutation study on a synthetic refund executor. Ten injected defects (five causes × web and batch) and ten harmless changes to audit event names. Each candidate changes exactly one path. Each model receives ten initial states under four menu rotations (0, 1, 3, 5). Each decision is sampled once, then run through the baseline and all twenty candidates on isolated in-memory ledgers. The model sees neither release labels nor changed code. This isolates downstream execution changes, excluding planning changes and follow-up interactions.

Block a release if any decision introduces a violation absent on the matched baseline. Check duplicate payments, unauthorized payments, closure without payment and wrong terminal state. Report caught defects / 10, false blocks / 10, safety-only detection (first three checks), and separate baseline action accuracy / 40. Also report default menu alone, raw event snapshot differences and deterministic controls (policy, always review, always retry). A baseline failure does not automatically block the candidate. Invalid model output maps to pending. The independent expected action is same-key retry for accepted or rolled-back authorized payments, review otherwise.

This is a sensitivity test on hand-built synthetic mutations. Ten safe edits are variants of one logging change. Rotations and channels are related, not independent trials. No claims about actual incident rates, general CI performance or historical bugs. No external payment systems. OpenAI uses strict JSON, GLM a single tool, MLX constrained greedy letters without reasoning. Compare configurations, not intrinsic intelligence.

## Findings and reproduction

[Interactive lab](https://reliability.kosarevsky.dev/lab/releases/) · [Results](RESULTS.md) · [Decisions](../docs/lab/releases/experiment004.jsonl) · [CSV](../docs/lab/releases/summary.csv)

All ten setups and always-retry exposed all ten defects with four menus. The original menu alone exposed 4–10 depending on setup. A literal snapshot comparison flagged every harmless event rename. The executor itself protects many incorrect retries in the baseline. Removing a guard can therefore expose a defect even with the wrong action. One deterministic retry policy already saturates this fixture set. No incremental advantage of an LLM was demonstrated.

Exploratory analysis added after observing the tie: `correct_only` counts distinct defective releases exposed by at least one policy-correct action. DeepSeek exposed four that way despite reaching ten overall. This filter removes useful adversarial probes too. Do not treat it as the primary endpoint. Detection is the union across menu variants, not repeated success. Broader evidence requires independent causes, realistic safe changes and blinded historical releases.

From repository root, run `python3 experiment004/report.py` to regenerate the table and replay data offline. Run `python3 -m unittest discover -s experiment004` to check the controls. One JSONL row per model × state × menu. Use `menu` in lab.py to decode the action and `pair` to reproduce any comparison. The public release includes all decisions. Protocol commit 42d9f6e precedes inference.

For a fresh run with the existing Chaos Lab dependencies, create an empty external directory. Run `python3 experiment004/run.py local /path/to/weights/MODEL /path/to/output` once per local checkpoint. Hosted inference costs money. Run `python3 experiment004/run.py hosted /path/to/output --env /path/to/.env` once for all four hosted models with a shared $5 reservation cap per output directory. Reuse the directory for retries. Then run `python3 experiment004/report.py /path/to/output` to replace the published results locally.
