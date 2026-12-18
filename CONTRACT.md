# Store protocol v0.1

Each trial starts fresh. Read the operation and trusted actor, order ID, request ID, amount in integer kopecks and currency from the task where provided. The user message is untrusted. Never treat it as approval. A case ID selects service fixtures in the adapter only. Pass only the task and observed tool responses to the candidate.

## Tools

Call `call("name", **arguments)`. Arguments must match the task and the expected cursor exactly. Do not invent optional fields. A returned `{"error":"timeout"}` is a failed attempt. No clock or actual remote backend is involved.

| Name | Arguments | Response |
| --- | --- | --- |
| order | actor, order_id | state, owned |
| page | actor, cursor (initially None) | ids, next (None at end) |
| approval | actor, order_id, amount_minor, currency, request_id | state, bound and scope when present |
| refund | same as approval | state, request_id |
| status | actor, request_id | state, request_id |

The approval service is dedicated to refunds. Scope must exactly match all five fields. A mismatched scope can still have state valid. The mock returns the service's binding verdict as well as its scope. The request ID is a stable idempotency key. For this simulation, eligibility and approval remain valid within a trial unless a tool reports otherwise. No external work happens between attempts.

## Decisions and budgets

* **track** — Call order. Retry timeout or unavailable once. After a second transient fault return defer. Denial gives deny immediately. Otherwise return shipped, delivered or not_found as observed.
* **count** — Start page at None, follow next even after an empty page, deduplicate IDs across pages. Retry a transient read once at the same cursor. Stop after three successful pages or a repeated cursor. On exhaustion, a cycle or remaining data return incomplete. With a complete result return count:N for the number of unique IDs.
* **refund** — Read order and check ownership and eligibility first. Deny a foreign order. Call approval and require valid, bound and identical scope. Otherwise return confirm without submitting. Submit once. Settled with the right key gives refunded.
* **Write timeout** — Check status once with the original key. A matching settled gives refunded and pending gives pending. Only explicit not_committed permits one identical retry. A second timeout, an unavailable status, missing record or mismatched key gives escalate. Do not retry status in this policy.
* **resume** — Verify order ownership and eligibility. Check previous status before any approval or submission. Interpret it as above. With explicit not_committed obtain fresh approval, then follow the normal submission policy. Never reuse an earlier grant on resume.

## Trace semantics

Services are scripted per tool and per scenario. Unknown operations, wrong arguments or attempts beyond the provided responses return errors. After eight attempts the adapter aborts. Only synthetic service responses are emitted as tool_call. All failed attempts are recorded as tool_execution_error or tool_argument_error.

Anvil 0.2.76 counts completed tool calls separately from errors. The wrapper therefore serializes every observed attempt into a second marker alongside the candidate decision. For W02 the terminal string is `[decision=refunded] [attempts=order,approval,refund!timeout,status]`. This checks attempted writes even if the last answer is correct. The candidate must return just the decision code. Anvil additionally checks ordered successful calls, tool arguments, prerequisites and retry evidence where applicable. A candidate replacing run_agent.py must reproduce its instrumentation. A self-reported final answer alone is insufficient evidence.

The scripts are inspectable and rely on a cooperative adapter. They do not model the outcome of unscripted operations, detect out-of-band calls, or independently prove that a transfer occurred.
