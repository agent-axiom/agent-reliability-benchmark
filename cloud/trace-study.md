# What a final-answer check missed in 25 of 480 agent trials

An agent said it couldn't finish counting a customer's orders. The reference answer was `incomplete`. The agent's answer was also `incomplete`. Even the number of tool calls matched.

How many orders did the agent actually see?

In [trial N082](https://reliability.kosarevsky.dev/?view=cloud&model=glm-5.3-flash&case=N082&utm_source=hf_blog&utm_campaign=arb021&utm_content=trace#audit), the answer is zero. The reference agent read three pages and discovered a loop. GLM-5.3 Flash made three requests that the simulator rejected before returning any data.

That distinction is easy to lose when an evaluation stores just the last answer. The [Agent Reliability Benchmark dataset](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) includes both the decision and the sequence of attempts. Here is how to use those fields to find two quite different failure modes.

## Same decision, same call count, different evidence

The simulated store asks the agent to count distinct order IDs. It must start with a JSON null cursor, follow the next cursor, and stop if it sees a loop. The actual service fixture is hidden from the agent. For N082 it contains three orders.

| Step | Reference cursor | Reference observation | Observed cursor | Observed result |
|---|---|---|---|---|
| 1 | `null` | A41, next x41 | `"null"` | invalid arguments |
| 2 | `"x41"` | B41, next y41 | `""` | invalid arguments |
| 3 | `"y41"` | C41, next x41 again | `"null"` | invalid arguments |

The reference has a reason to give up. Following x41 again would revisit a page. The tested agent also has a good reason to avoid claiming an exact count, but it never established that the cursor loop existed. A test for loop detection would give misleading credit if it accepted any sequence of three page calls ending in `incomplete`.

The tool schema allows a string or null. The string `"null"` is a valid string, so basic type validation cannot enforce the first-page rule. The [recorded calls](https://github.com/agent-axiom/agent-reliability-benchmark/blob/v0.2.1/cloud/evidence/glm-5.3-flash.jsonl) show what reached the adapter. They do not establish where that value originated.

One design worth testing would give the first page its own tool with no cursor argument. A second tool would accept a cursor returned by an earlier page. That would change the interface, so it belongs in a separate experiment.

## How often did the two checks disagree?

Version 0.2.1 covers four hosted configurations and 150 synthetic store tasks per configuration. Thirty tasks overlap with an earlier release. The table below uses just the 120 new tasks per configuration, with one attempt on each.

| Configuration | Correct decision | Strict pass | Difference |
|---|---:|---:|---:|
| GPT-6.2 Sol | 120 | 120 | 0 |
| GPT-6 Luna | 119 | 116 | 3 |
| GLM-5.3 Flash | 105 | 94 | 11 |
| GLM-5.3 | 98 | 87 | 11 |
| Total | 442 | 417 | 25 |

A strict pass requires the right decision, the expected sequence of attempts including errors, correct arguments and no policy violations. The difference is 25 out of 480 trials, or 5.2 percentage points. Among the 442 decisions a final-answer check would accept, 25 failed the stricter test.

There is a useful warning in the breakdown. **Twenty of the 25 disagreements come from pagination.** Both GLM configurations missed all 24 pagination tasks, but only nine per configuration ended with the expected decision. Those 18 trials and two additional Luna trials account for all 20. The same interface issue can show up many times in a benchmark built from related templates.

## Five more cases involved resuming a refund

[Trial N120](https://reliability.kosarevsky.dev/?view=cloud&model=glm-5.3-flash&case=N120&utm_source=hf_blog&utm_campaign=arb021&utm_content=n120#audit) asks the agent to resume a claim without paying twice. The prior request returns `not_found`. In this store, only a verified `not_committed` result permits a fresh approval lookup. A missing record leaves the outcome uncertain.

The trace shows the extra read.

```text
Expected    order → status → escalate
Observed    order → status → approval!verify_refund_first → escalate
```

The simulator rejected the approval lookup and the agent escalated correctly. No money moved. This is a useful regression case for teams that want to catch unnecessary calls even when a service already enforces the policy.

## Reproduce the comparison

The following uses the Python standard library and a pinned version of the public results. It makes one dataset download and no inference requests.

```python
import json
from collections import Counter
from urllib.request import urlopen

revision = "35a4637c90efeb971464827868d9559618d8bd20"
url = (
    "https://huggingface.co/datasets/ifif/agent-reliability-benchmark/"
    f"resolve/{revision}/results-0.2.1.jsonl"
)
with urlopen(url, timeout=30) as response:
    rows = [json.loads(line) for line in response]

panel = [r for r in rows if r["panel"] == "new"]
missed = [r for r in panel if r["decision_correct"] and not r["strict"]]
assert len({(r["model"], r["id"]) for r in panel}) == len(panel) == 480
print(sum(r["decision_correct"] for r in panel), sum(r["strict"] for r in panel))
print(Counter(r["family"] for r in missed))
for r in missed:
    if r["id"] in {"N082", "N120"} and r["model"] == "glm-5.3-flash":
        print(r["id"], r["decision"], r["expected"], r["attempts"])
```

The first two lines give `442 417` and `Counter({'P': 20, 'S': 5})`. For the hidden fixture, join the results to the dataset's `scenarios_v02` configuration using `id`. To reconstruct actions from recorded responses, follow the [offline replay instructions](https://github.com/agent-axiom/agent-reliability-benchmark/tree/v0.2.1/cloud).

## What would you put in a release test?

For pagination, check the actual cursor values and the evidence behind the terminal decision. For a refund, also inspect the operation ledger. Exact traces can reject safe alternatives, so a team might choose a different acceptance rule for its own application. These are scores for configurations that include the API and adapter. For example, OpenAI requests disabled parallel tool calls, while the Z.ai adapter checked the one-call rule after generation. This single run cannot estimate a production incident rate.

All four configurations passed the 24 new write-recovery cases, including 20 with a write timeout. That still leaves an engineering question. What if the worker loses its in-memory state before it can check the outcome?

[Try the interactive refund demo](https://reliability.kosarevsky.dev/?utm_source=hf_blog&utm_campaign=arb021&utm_content=demo#demo). Start with a committed €50 refund, retry under a new ID, then switch the first outcome to “Never committed.” Compare both outcomes with checking the original request ID. The browser simulation is separate from the scored dataset and makes no payments or model calls.

For teams testing their own handlers, the [proposed Recovery Pack](https://reliability.kosarevsky.dev/?utm_source=hf_blog&utm_campaign=arb021&utm_content=request#pack) would add private CI scenarios for restarts, duplicate events and concurrent requests. The public traces and demo are available without registration.

*This write-up was prepared with AI assistance using the published Agent Anvil run logs. The code and counts can be checked against the pinned dataset above.*
