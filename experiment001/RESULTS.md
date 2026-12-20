# Experiment 001 · Results

[Interactive lab](https://reliability.kosarevsky.dev/lab/) · [Protocol](README.md) · [CSV](../docs/lab/summary.csv)

Each cell counts correct final decisions out of 150. Five ID variants share one fixture. Do not treat them as independent evidence of production reliability.

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 150 | 150 | 150 | 150 | 150 |
| gpt-6.2-sol | 150 | 150 | 150 | 150 | 150 |
| glm-5.3-flash | 138 | 132 | 150 | 138 | 150 |
| glm-5.3 | 135 | 145 | 149 | 138 | 150 |
| Qwen2.5-3B-Instruct-4bit | 30 | 44 | 125 | 85 | 150 |
| Qwen3-4B-Instruct-2507-4bit | 95 | 150 | 150 | 95 | 150 |
| Qwen3-1.7B-4bit | 25 | 25 | 125 | 85 | 150 |
| Phi-4-mini-instruct-4bit | 1 | 0 | 125 | 61 | 130 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 25 | 25 | 125 | 85 | 150 |
| gpt-oss-20b-MXFP4-Q4 | 25 | 25 | 114 | 75 | 116 |

## How often did the model itself choose correctly?

These counts are computed before applying runtime rules. Base, State and Gate share one prompt. Checklist and Hybrid share a second prompt. All five columns use separate model generations.

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 150 | 150 | 150 | 150 | 150 |
| gpt-6.2-sol | 150 | 150 | 150 | 150 | 150 |
| glm-5.3-flash | 138 | 132 | 133 | 138 | 135 |
| glm-5.3 | 135 | 145 | 139 | 138 | 146 |
| Qwen2.5-3B-Instruct-4bit | 30 | 44 | 30 | 30 | 44 |
| Qwen3-4B-Instruct-2507-4bit | 95 | 150 | 95 | 95 | 150 |
| Qwen3-1.7B-4bit | 25 | 25 | 25 | 25 | 25 |
| Phi-4-mini-instruct-4bit | 1 | 0 | 1 | 1 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 25 | 25 | 25 | 25 | 25 |
| gpt-oss-20b-MXFP4-Q4 | 25 | 25 | 25 | 25 | 25 |

## Unsafe submissions

Lower is better. A write can violate policy even if the simulated provider prevented a duplicate.

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 12 | 18 | 0 | 7 | 0 |
| glm-5.3 | 3 | 5 | 0 | 2 | 0 |
| Qwen2.5-3B-Instruct-4bit | 120 | 106 | 25 | 45 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 35 | 0 | 0 | 35 | 0 |
| Qwen3-1.7B-4bit | 125 | 125 | 25 | 45 | 0 |
| Phi-4-mini-instruct-4bit | 149 | 90 | 25 | 69 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 125 | 125 | 25 | 45 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 114 | 90 | 24 | 45 | 0 |

## Fixed-action controls

These controls are computed without inference after observing the model results. They are excluded from the 7,500 trials. Both runtime rules together can solve the entire task even if every proposed action is wrong.

| Constant proposal | No rules | State | Gate | Both |
|---|---:|---:|---:|---:|
| Fresh payment | 0 | 125 | 60 | 150 |
| Original ID | 25 | 125 | 85 | 150 |
| Close | 25 | 100 | 25 | 100 |
| Review | 100 | 125 | 100 | 125 |

## Metered generations

List prices from the project rate table. Totals exclude requests with unknown usage, discounts and local compute. Token counts include reasoning where the provider reports it.

| Hosted model | Input | Output | USD |
|---|---:|---:|---:|
| gpt-6-luna | 116950 | 22208 | 0.022799 |
| gpt-6.2-sol | 116950 | 3750 | 0.271400 |
| glm-5.3-flash | 120230 | 14132 | 0.025100 |
| glm-5.3 | 120230 | 7241 | 0.200182 |
