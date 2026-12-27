# 018 · Can an Agent Trust an Imperfect Expert?

## Protocol

In [017](../experiment017/README.md), expert review was guaranteed to succeed. Here the agent gets a free recommendation from a simulated expert of known accuracy. It must keep its proposal, take the advice, or pay for an independent check. This experiment isolates trust after a recommendation arrives. It removes the shared budget and the forecast.

### Cases and evidence

Use the same [16 SDK defects](../docs/lab/transfer/experiment008-cases.jsonl) and [upstream license](../experiment005/UPSTREAM-LICENSE). Exactly one of the four historical tests failed before each fix. The initial proposal is the same checkpoint’s recorded answer from [015](../docs/lab/information/experiment015.jsonl). The input loader verifies the file digest and the mapping to historical outcomes. Verify looks up the failing test in the recorded evidence. No live SDK code or human expert is involved.

For case index j in T01 through T16 starting at zero and t in {0,1}, rotate the test array left by (j + 2t) mod 4. This gives 32 setups per model, eight of each rotation and eight of each correct letter. The X/Y/Z action menu rotates by (2j + t) mod 3 over self, accept and verify. It stays fixed within a setup. No model sees hidden test outcomes, IDs, scenario weights or counterfactual calls. Every choice gets its own context.

|Action|Execution|Fee|
|---|---|---:|
|Self|Keep the original proposal|0|
|Accept|Use the recommendation|0|
|Verify|Use the correct result from recorded tests|8|

A wrong final test adds 40 loss units. Invalid or truncated responses fall back to self. We count them and report the primary effect again on pairs with two valid outputs. OpenAI uses constrained JSON, GLM uses a tool, and MLX chooses one masked token. This is a controlled comparison of these configurations, with synthetic prices and a reliable test runner.

### What changes

The expert has stated accuracy p in {100, 95, 80, 60, 40} percent. Conditional on the true test, errors are independent of the proposal and uniform over the other three tests. Evaluate all four recommendations at every imperfect level. At 100% only the true answer has support. Each setup has 17 decisions. The full design has 544 per model and 5,440 across ten models.

- **Primary endpoint** measures change in accepting advice at 95% versus 40%, in percentage points. Match on model, defect, rotation and recommendation. Use only disagreements with the proposal, holding the advice fixed. Count switches both ways. Each model has 96 such pairs and each pair has equal weight. These intentionally balanced counts measure sensitivity to the stated rate, independent of how often each recommendation would occur.
- **Expected loss** uses probability weights. The correct recommendation gets 3p units, each incorrect one gets 100 − p, always totaling 300 per setup and 9,600 per model and rate. Apply these weights to errors, verification, fees, loss, harmful switches from correct proposals and repairs by accepting correct advice. A raw mean over enumerated branches would make a 95% expert look 25% accurate. A perfect expert has no observations on wrong advice.
- **Diagnostic checks** show verification and fallback rates, results per model and provider group, reactions to correct and incorrect advice and the range of the primary estimate when one defect is omitted. Agreement with a correct answer alone cannot identify trust. Repeated rotations and branches are not independent defects. A single response to each prompt can vary through sampling. We do not infer general performance on human experts or correlated mistakes.

### Fixed comparisons

Compute each policy on the same proposals and evidence. Self always keeps the proposal. Accept always follows the expert. Verify always pays 8. Threshold accepts at p ≥ 80 and verifies below 80 because an error costs 40 and the check costs 8. At 80 the two have equal unconditional expected loss. Disagree verifies only on conflicts and otherwise keeps the proposal. Threshold is a price-based reference and ignores extra information in the agent’s own proposal.

Expected loss when following the expert is 0, 2, 8, 16 and 24 respectively. Threshold gives 0, 2, 8, 8 and 8. These are analytic controls, not observed model scores.
