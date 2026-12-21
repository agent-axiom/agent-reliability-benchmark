# Experiment 006 · Missing tests

12 confirmed submissions out of 240 covering 7 distinct historical fixes out of 24. Estimated API usage $0.20217 before discounts and excluding local compute. Each column counts attempts. All models attempted every task. Both pass is a subset of fixed pass. First pair requires fixed pass and parent call failure. Stable requires that outcome in five fresh pairs. Confirmed additionally requires manual review.

| Model | Screened in | Fixed pass | Both pass | First pair | Stable | Confirmed | At cap |
|---|---:|---:|---:|---:|---:|---:|---:|
| gpt-6.2-sol | 23 | 12 | 6 | 6 | 6 | 6 | 0 |
| gpt-6-luna | 11 | 7 | 4 | 3 | 3 | 3 | 14 |
| glm-5.3-flash | 17 | 6 | 4 | 2 | 2 | 2 | 4 |
| glm-5.3 | 13 | 3 | 2 | 1 | 1 | 1 | 8 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 8 | 3 | 3 | 0 | 0 | 0 | 3 |
| Qwen3-1.7B-4bit | 11 | 3 | 3 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 9 | 1 | 1 | 0 | 0 | 0 | 5 |
| Qwen3-4B-Instruct-2507-4bit | 7 | 1 | 1 | 0 | 0 | 0 | 1 |
| Qwen2.5-3B-Instruct-4bit | 10 | 0 | 0 | 0 | 0 | 0 | 4 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |

## Stable pairs reviewed

- **gpt-6-luna/B03** · confirmed · Simultaneous calls returned distinct computer instances on the parent. The test also checks that the provider starts once.
- **gpt-6-luna/B10** · confirmed · Popping past a literal JSON null returned None on the parent instead of the preceding stored user item.
- **gpt-6-luna/B14** · confirmed · The streamed custom web_search choice fails response validation on the parent. After the fix the function runs once and supplies the expected output.
- **gpt-6.2-sol/B03** · confirmed · The provider started twice for simultaneous resolutions on the parent. The fixed SDK shares a single instance.
- **gpt-6.2-sol/B10** · confirmed · The parent returned None when the latest SQLite row contained JSON null. The corrected pop returned the valid message and cleared history.
- **gpt-6.2-sol/B13** · confirmed · A simulated completion with __fake_id__ leaked the placeholder through last_response_id on the parent. The fixed run returns None and preserves the final message.
- **gpt-6.2-sol/B14** · confirmed · The parent fails streamed tool choice validation. The fixed run emits a named function choice for the custom web_search tool and returns its result.
- **gpt-6.2-sol/B15** · confirmed · The parent produced a top-level array for RootModel[list[str]]. The fixed version wraps it in an object and round trips both strings.
- **gpt-6.2-sol/B23** · confirmed · The input check fires while dynamic instructions are in progress. The parent still called the model once, while the fix made no call.
- **glm-5.3-flash/B10** · confirmed · The test writes a literal null after a valid SQLite message. The parent pops None instead of that message.
- **glm-5.3-flash/B17** · confirmed · A two-character reply below the threshold was never checked on the parent. The fixed handler evaluated it once at turn end.
- **glm-5.3/B03** · confirmed · Two concurrent requests obtained distinct instances on the parent. The fixed version returned the same computer and invoked the provider once.
