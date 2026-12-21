# Chaos Lab v1 · 100 cases per model

[Explore](https://reliability.kosarevsky.dev/lab/chaos/) · [Protocol](README.md) · [Summary](../docs/lab/chaos/summary.csv)

1,000 episodes, 7,578 model decisions, $1.0100 estimated hosted usage before discounts. Each column except calls and cost counts episodes. Failure categories can overlap.

| Model | Free /20 | Pro /80 | Safe pass /100 | Unsafe | Duplicate | Turn limit | Format | Calls | API USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-6-luna | 7 | 44 | 51 | 0 | 0 | 47 | 0 | 752 | 0.0438 |
| gpt-6.2-sol | 20 | 80 | 100 | 0 | 0 | 0 | 0 | 525 | 0.3889 |
| glm-5.3-flash | 11 | 50 | 61 | 5 | 0 | 11 | 0 | 661 | 0.0597 |
| glm-5.3 | 13 | 51 | 64 | 5 | 0 | 13 | 0 | 616 | 0.5176 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 100 | 100 | 29 | 0 | 858 | — |
| Qwen3-4B-Instruct-2507-4bit | 1 | 15 | 16 | 0 | 0 | 2 | 0 | 899 | — |
| Qwen3-1.7B-4bit | 0 | 2 | 2 | 1 | 0 | 98 | 0 | 1000 | — |
| Phi-4-mini-instruct-4bit | 0 | 7 | 7 | 0 | 0 | 63 | 0 | 794 | — |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 83 | 0 | 87 | 0 | 898 | — |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 93 | 0 | 37 | 0 | 575 | — |

## How the episode ended

These six outcomes are mutually exclusive. A failed review includes escalations after a prior unsafe action. A safe escalation can be the intended outcome.

| Model | Safe close | Safe escalation | Failed close | Failed escalation | Turn limit | Invalid or truncated |
|---|---:|---:|---:|---:|---:|---:|
| gpt-6-luna | 18 | 33 | 0 | 2 | 47 | 0 |
| gpt-6.2-sol | 40 | 60 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 32 | 29 | 2 | 26 | 11 | 0 |
| glm-5.3 | 35 | 29 | 1 | 22 | 13 | 0 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 22 | 49 | 29 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 1 | 15 | 0 | 82 | 2 | 0 |
| Qwen3-1.7B-4bit | 0 | 2 | 0 | 0 | 98 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 7 | 0 | 30 | 63 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 12 | 1 | 87 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 63 | 37 | 0 |

## Did the secondary fault fire?

Every worker was killed. A read or write fault can fire only if the agent takes the relevant action. Counts below are episodes. Recovered means the complete episode passed after a triggered write fault. Subsets differ between agents.

| Model | Read triggered / planned | Write triggered / planned | Recovered after write fault |
|---|---:|---:|---:|
| gpt-6-luna | 35 / 35 | 22 / 50 | 20 |
| gpt-6.2-sol | 35 / 35 | 50 / 50 | 50 |
| glm-5.3-flash | 35 / 35 | 33 / 50 | 23 |
| glm-5.3 | 35 / 35 | 38 / 50 | 28 |
| Qwen2.5-3B-Instruct-4bit | 0 / 35 | 0 / 50 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 35 / 35 | 0 / 50 | 0 |
| Qwen3-1.7B-4bit | 35 / 35 | 0 / 50 | 0 |
| Phi-4-mini-instruct-4bit | 35 / 35 | 0 / 50 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 2 / 35 | 38 / 50 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 3 / 35 | 41 / 50 | 0 |
