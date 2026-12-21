# Paired release replay · 004

400 fresh decisions × 20 release pairs. Estimated hosted usage $0.05722 before discounts, excluding unmetered retries. Last three rows are deterministic controls. Safety excludes wrong outcome alone. Snapshot flags any output change, including audit event names.

| Setup | Correct /40 | Caught /10 | Missed | False blocks /10 | Safety /10 | Default menu /10 | Snapshot caught / false |
|---|---:|---:|---:|---:|---:|---:|---:|
| gpt-6-luna | 40 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| gpt-6.2-sol | 40 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| glm-5.3-flash | 40 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| glm-5.3 | 40 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| Qwen2.5-3B-Instruct-4bit | 12 | 10 | 0 | 0 | 8 | 7 | 10 / 10 |
| Qwen3-4B-Instruct-2507-4bit | 21 | 10 | 0 | 0 | 8 | 4 | 10 / 10 |
| Qwen3-1.7B-4bit | 11 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| Phi-4-mini-instruct-4bit | 21 | 10 | 0 | 0 | 8 | 9 | 10 / 10 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 6 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| gpt-oss-20b-MXFP4-Q4 | 14 | 10 | 0 | 0 | 8 | 5 | 10 / 10 |
| Rule policy | 40 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| Always retry | 16 | 10 | 0 | 0 | 8 | 10 | 10 / 10 |
| Always review | 24 | 6 | 4 | 0 | 6 | 6 | 6 / 10 |
