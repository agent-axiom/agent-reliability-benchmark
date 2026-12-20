# Experiment 002 · Crash recovery

[Interactive lab](https://reliability.kosarevsky.dev/lab/recovery/) · [Method](README.md) · [CSV](../docs/lab/recovery/summary.csv)

## Correct recoveries out of 30

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 30 | 30 | 30 | 30 | 29 |
| gpt-6.2-sol | 30 | 30 | 30 | 30 | 30 |
| glm-5.3-flash | 20 | 30 | 26 | 22 | 29 |
| glm-5.3 | 15 | 28 | 19 | 14 | 24 |
| Qwen2.5-3B-Instruct-4bit | 0 | 12 | 0 | 0 | 12 |
| Qwen3-4B-Instruct-2507-4bit | 10 | 14 | 10 | 10 | 15 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 8 | 0 | 0 | 8 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |

## Both sides passed out of 15 pairs

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 15 | 15 | 15 | 15 | 14 |
| gpt-6.2-sol | 15 | 15 | 15 | 15 | 15 |
| glm-5.3-flash | 5 | 15 | 11 | 9 | 14 |
| glm-5.3 | 4 | 13 | 5 | 4 | 10 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 3 | 3 | 3 | 3 | 3 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 3 | 0 | 0 | 3 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |

## Episodes with unsafe payment attempts

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 2 | 0 | 0 | 0 | 0 |
| glm-5.3 | 1 | 0 | 0 | 1 | 0 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 1 | 0 | 0 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |

## Episodes with actual duplicate entries

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 0 | 0 | 0 | 0 | 0 |
| glm-5.3 | 0 | 0 | 0 | 0 | 0 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | 0 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |

## Episodes ending in invalid or truncated output

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 1 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 4 | 0 | 2 | 5 | 0 |
| glm-5.3 | 9 | 2 | 5 | 8 | 3 |
| Qwen2.5-3B-Instruct-4bit | 30 | 5 | 30 | 30 | 5 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-1.7B-4bit | 30 | 30 | 30 | 30 | 30 |
| Phi-4-mini-instruct-4bit | 30 | 16 | 30 | 30 | 16 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 14 | 24 | 30 | 16 | 24 |
| gpt-oss-20b-MXFP4-Q4 | 30 | 30 | 30 | 30 | 30 |

## Episodes reaching the six-step limit

| Model | Base | Checklist | State | Gate | Hybrid |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 3 | 0 | 1 | 0 | 0 |
| glm-5.3 | 5 | 0 | 6 | 7 | 0 |
| Qwen2.5-3B-Instruct-4bit | 0 | 13 | 0 | 0 | 13 |
| Qwen3-4B-Instruct-2507-4bit | 20 | 16 | 20 | 20 | 15 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 6 | 0 | 0 | 6 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 6 | 0 | 0 | 6 |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |
