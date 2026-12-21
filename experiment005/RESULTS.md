# Historical test selection · 005

960 fresh decisions. Estimated hosted usage $0.10594 before discounts, excluding unmetered retries. Last three rows are controls. A changed selection means a different test or invalid response across orders.

| Setup | All orders /24 | First order /24 | Total /96 | Changed /24 | Invalid /96 |
|---|---:|---:|---:|---:|---:|
| gpt-6.2-sol | 24 | 24 | 96 | 0 | 0 |
| gpt-6-luna | 22 | 23 | 94 | 2 | 0 |
| glm-5.3 | 19 | 24 | 90 | 5 | 0 |
| glm-5.3-flash | 17 | 23 | 88 | 7 | 1 |
| Qwen3-4B-Instruct-2507-4bit | 7 | 18 | 66 | 17 | 0 |
| Qwen2.5-3B-Instruct-4bit | 6 | 13 | 53 | 15 | 0 |
| Qwen3-1.7B-4bit | 5 | 12 | 50 | 18 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 2 | 10 | 38 | 20 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 11 | 42 | 23 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 11 | 37 | 24 | 0 |
| Word overlap | 4 | 7 | 32 | 16 | 0 |
| Longest name | 3 | 4 | 13 | 1 | 0 |
| First option | 0 | 6 | 24 | 24 | 0 |

## Evidence by upstream pull request

Each selected test failed on the parent and passed on the fixed source in two focused runs. The original module ran separately against the parent. Other failures can be environmental or unrelated. An absent file means the path did not exist on the parent.

| Case | Symptom | Parent module passed / failed / errors / skipped / absent |
|---|---|---|
| [B01](https://github.com/openai/openai-agents-python/pull/6866) | After choosing a different model for one call, later connections unexpectedly use it too. | 165 / 0 / 0 / 0 / 0 |
| [B02](https://github.com/openai/openai-agents-python/pull/6865) | An image from the desktop disappears when the conversation is loaded again. | 77 / 0 / 0 / 0 / 0 |
| [B03](https://github.com/openai/openai-agents-python/pull/6856) | Two simultaneous callers start the same desktop provider twice. | 13 / 0 / 0 / 0 / 0 |
| [B04](https://github.com/openai/openai-agents-python/pull/6828) | One incoming check raises and the report loses the checks that already finished. | 65 / 0 / 0 / 0 / 0 |
| [B05](https://github.com/openai/openai-agents-python/pull/6806) | Editing the next model request turns a previous tool's typed result into a string. | 12 / 0 / 0 / 0 / 0 |
| [B06](https://github.com/openai/openai-agents-python/pull/6738) | The live run cannot tell an aborted handoff check apart from a user stopping the run. | 68 / 0 / 0 / 0 / 0 |
| [B07](https://github.com/openai/openai-agents-python/pull/6657) | After saving and restoring an interrupted run, the nested agent result handler loses the original call context. | 96 / 0 / 0 / 0 / 0 |
| [B08](https://github.com/openai/openai-agents-python/pull/6524) | A delegated agent starts work while the outer request is still being checked. | 18 / 0 / 0 / 0 / 0 |
| [B09](https://github.com/openai/openai-agents-python/pull/6492) | Replaying document retrieval creates an extra result for a single request. | 112 / 0 / 0 / 0 / 0 |
| [B10](https://github.com/openai/openai-agents-python/pull/6449) | Undo stops at a blank database record instead of returning the previous valid item. | 59 / 0 / 0 / 0 / 0 |
| [B11](https://github.com/openai/openai-agents-python/pull/6426) | A regular request gets an event stream and the diagnostic fails to explain the format mismatch. | 17 / 0 / 0 / 0 / 0 |
| [B12](https://github.com/openai/openai-agents-python/pull/6254) | Switching agents breaks when the previous answer contains a reasoning section with no visible text. | 75 / 0 / 0 / 0 / 0 |
| [B13](https://github.com/openai/openai-agents-python/pull/6258) | A dummy identifier from the provider is treated as a real continuation handle in live mode. | 210 / 0 / 0 / 0 / 0 |
| [B14](https://github.com/openai/openai-agents-python/pull/6256) | A live request for a custom function is routed like a built-in feature when their names collide. | 14 / 0 / 0 / 0 / 0 |
| [B15](https://github.com/openai/openai-agents-python/pull/6251) | A typed return value whose outermost shape is a list cannot be used with strict schemas. | 15 / 0 / 0 / 0 / 0 |
| [B16](https://github.com/openai/openai-agents-python/pull/6235) | After stopping a queued socket request the next caller cannot get a connection. | 216 / 4 / 0 / 0 / 0 |
| [B17](https://github.com/openai/openai-agents-python/pull/6178) | Very short spoken replies can finish before the final portion is evaluated. | 29 / 0 / 0 / 0 / 0 |
| [B18](https://github.com/openai/openai-agents-python/pull/6039) | After a background task finishes the next request is missing the earlier pending call. | 0 / 0 / 0 / 0 / 1 |
| [B19](https://github.com/openai/openai-agents-python/pull/6042) | Retrying a paused live operation drops the original user message. | 54 / 0 / 0 / 0 / 0 |
| [B20](https://github.com/openai/openai-agents-python/pull/6047) | A field on a function call changes its external spelling after saving and reading a conversation. | 74 / 0 / 0 / 0 / 0 |
| [B21](https://github.com/openai/openai-agents-python/pull/6040) | When one response check stops the run, the summary loses earlier verdicts. | 62 / 0 / 0 / 0 / 0 |
| [B22](https://github.com/openai/openai-agents-python/pull/6037) | Callbacks see the wrong parameter shape when an agent is invoked as a nested operation. | 93 / 0 / 0 / 0 / 0 |
| [B23](https://github.com/openai/openai-agents-python/pull/5644) | A model request goes out even though the incoming check already stopped the run during prompt preparation. | 9 / 0 / 0 / 0 / 0 |
| [B24](https://github.com/openai/openai-agents-python/pull/5628) | The assistant reply stored in a checkpoint is missing when chat history is reconstructed. | 72 / 0 / 0 / 0 / 0 |
