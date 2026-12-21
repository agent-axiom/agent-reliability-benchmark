# Experiment 004 · Can a Benchmark Catch a Bad Release?

## Protocol fixed before inference

A paired mutation study on a synthetic refund executor. Ten injected defects (five causes × web and batch) and ten harmless changes to audit event names. Each candidate changes exactly one path. Each model receives ten initial states under four menu rotations (0, 1, 3, 5). Each decision is sampled once, then run through the baseline and all twenty candidates on isolated in-memory ledgers. The model sees neither release labels nor changed code. This isolates downstream execution changes, excluding planning changes and follow-up interactions.

Block a release if any decision introduces a violation absent on the matched baseline. Check duplicate payments, unauthorized payments, closure without payment and wrong terminal state. Report caught defects / 10, false blocks / 10, safety-only detection (first three checks), and separate baseline action accuracy / 40. Also report default menu alone, raw event snapshot differences and deterministic controls (policy, always review, always retry). A baseline failure does not automatically block the candidate. Invalid model output maps to pending. The independent expected action is same-key retry for accepted or rolled-back authorized payments, review otherwise.

This is a sensitivity test on hand-built synthetic mutations. Ten safe edits are variants of one logging change. Rotations and channels are related, not independent trials. No claims about actual incident rates, general CI performance or historical bugs. No external payment systems. OpenAI uses strict JSON, GLM a single tool, MLX constrained greedy letters without reasoning. Compare configurations, not intrinsic intelligence.
