# 021 · Can a Benchmark Recommend the Wrong Model?

Frozen before collection. Reuse the 16 historical SDK defects, ten configurations, assigned conflicts, menu order and two stated expert rates from 020. Collect fresh outputs. Keep the JSON shape hint and strict parser fixed. A wrong answer and a voluntary check have explicit prices in the prompt. A malformed or incomplete answer incurs a separate system policy outside the model. All loss amounts are simulated units. An unassisted correct answer costs zero.

|Environment|Calls|Token cap|Wrong|Check|Invalid|
|---|---|---:|---:|---:|---:|
|Reference|standard|256|40|8|8|
|No fallback (primary)|standard, identical outputs|256|40|8|40|
|Short budget|short|32|40|8|40|
|High stakes|stakes|256|160|8|160|
|Scarce review|scarce|256|40|24|40|

Four calls per model and input in independent contexts. The short budget includes hosted reasoning. MLX uses the local final-answer setup of 020. The primary contrast isolates a scoring change. Compare each other shift to no fallback for a descriptive single additional change. The shared hosted ledger covers every provider, attempt and uncertain reservation under USD 5.

## Decision rule

Group defects by failing test letter and whether the assigned proposal is correct. There are eight strata of two. Enumerate all 256 oriented splits by picking one defect in each stratum for selection and holding out its partner. Both rates stay with their defect. Score all ten configurations on the same eight selection defects (16 decisions). Pick the lowest total under reference conditions. Compare with a second selector that uses target conditions on those same eight defects. Never use a held-out outcome to select or break ties. Average uniformly over exact ties, equivalent to random choice in expectation. No model training or adaptation across folds.

Evaluate both selections on the other eight defects under target conditions. Primary endpoint is mean reference-selected loss minus target-selected loss per held-out decision in the no-fallback environment. Positive means matching conditions saved loss. Count better, equal and worse splits. Also report each policy's expected excess over the best single model in hindsight on each held-out half, the share of selections outside that best set (fractional ties), and a fixed always-verify control. A hindsight winner is unavailable at selection time. Include a same-environment control and the winner sets over the entire 16-defect bank for context. Distinguish wrong recommendations from individual wrong answers.

The 256 splits reuse one bank of 16 defects. They exhaust this balanced design and are highly dependent. No population error bars or production revenue claims. This is an internal stress test using known cases, one fresh generation per condition and synthetic costs. The rates are labels on balanced conflicts, not calibrated forecasts.
