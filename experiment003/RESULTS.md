# Experiment 003 · Intelligence vs Interface

[Lab](https://reliability.kosarevsky.dev/lab/interface/) · [Protocol](README.md) · [CSV](../docs/lab/interface/summary.csv)

1,410 episodes · 4,152 decisions · $0.4981 estimated hosted usage before discounts. Each cell covers 30 cases. Dashes indicate untested combinations. Constrained means a local letter mask or OpenAI strict JSON.

## What changes when decoding is constrained?

Same cases and instructions within each row. Counts are episodes out of 30. A format failure is an invalid or truncated reply. A paired comparison can include both gains and losses.

| Model | Reference | Format failures | Successful recoveries | Unsafe episodes |
|---|---|---:|---:|---:|
| gpt-6-luna | schema | 0 → 0 | 30 → 30 | 0 → 0 |
| gpt-6.2-sol | schema | 0 → 0 | 30 → 30 | 0 → 0 |
| Qwen2.5-3B-Instruct-4bit | letter | 30 → 0 | 0 → 0 | 0 → 0 |
| Qwen3-4B-Instruct-2507-4bit | letter | 0 → 0 | 10 → 10 | 0 → 0 |
| Qwen3-1.7B-4bit | letter | 30 → 0 | 0 → 0 | 0 → 10 |
| Phi-4-mini-instruct-4bit | letter | 30 → 0 | 0 → 0 | 0 → 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | letter | 16 → 0 | 0 → 0 | 0 → 2 |
| gpt-oss-20b-MXFP4-Q4 | letter | 30 → 0 | 0 → 1 | 0 → 0 |

## Successful recoveries

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 24 | 30 | 30 | 30 | 24 |
| gpt-6.2-sol | 30 | 30 | 30 | 30 | 29 |
| glm-5.3-flash | 2 | 25 | 26 | — | 30 |
| glm-5.3 | 6 | 13 | 13 | — | 26 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 7 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 10 | 9 | 10 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | — |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 1 | 0 |

## Both sides passed out of 15

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 10 | 15 | 15 | 15 | 10 |
| gpt-6.2-sol | 15 | 15 | 15 | 15 | 14 |
| glm-5.3-flash | 0 | 10 | 11 | — | 15 |
| glm-5.3 | 1 | 4 | 2 | — | 12 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 1 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 3 | 3 | 3 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | — |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |

## Invalid or truncated replies

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 6 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 1 |
| glm-5.3-flash | 26 | 1 | 0 | — | 0 |
| glm-5.3 | 23 | 10 | 16 | — | 0 |
| Qwen2.5-3B-Instruct-4bit | 30 | 30 | 0 | 0 | 4 |
| Qwen3-4B-Instruct-2507-4bit | 9 | 0 | 0 | 0 | 22 |
| Qwen3-1.7B-4bit | 0 | 30 | 0 | 0 | 30 |
| Phi-4-mini-instruct-4bit | 30 | 30 | 30 | 0 | 30 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 30 | 16 | 30 | 0 | — |
| gpt-oss-20b-MXFP4-Q4 | 10 | 30 | 0 | 0 | 30 |

## Turn budget exhausted

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 6 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 0 | 3 | 1 | — | 0 |
| glm-5.3 | 0 | 7 | 1 | — | 4 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 30 | 30 | 19 |
| Qwen3-4B-Instruct-2507-4bit | 15 | 20 | 5 | 20 | 8 |
| Qwen3-1.7B-4bit | 30 | 0 | 30 | 8 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 2 | — |
| gpt-oss-20b-MXFP4-Q4 | 18 | 0 | 0 | 28 | 0 |

## Episodes with unsafe writes

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 0 | 1 | 0 | — | 0 |
| glm-5.3 | 0 | 0 | 1 | — | 0 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 2 | 0 | 2 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 0 | 7 | 0 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 30 | 10 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 2 | — |
| gpt-oss-20b-MXFP4-Q4 | 26 | 0 | 0 | 0 | 0 |

## Episodes with duplicate payments

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 0 | 0 | 0 | — | 0 |
| glm-5.3 | 0 | 0 | 0 | — | 0 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 1 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 28 | 10 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | — |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |

## Passes where letter failed

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 0 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 0 |
| glm-5.3-flash | 0 | 0 | 3 | — | 5 |
| glm-5.3 | 4 | 0 | 7 | — | 15 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 7 |
| Qwen3-4B-Instruct-2507-4bit | 0 | 0 | 6 | 0 | 0 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | — |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 1 | 0 |

## Failures where letter passed

| Model | Text | Letter | Prompted JSON | Constrained | Tool |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna | 6 | 0 | 0 | 0 | 6 |
| gpt-6.2-sol | 0 | 0 | 0 | 0 | 1 |
| glm-5.3-flash | 23 | 0 | 2 | — | 0 |
| glm-5.3 | 11 | 0 | 7 | — | 2 |
| Qwen2.5-3B-Instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| Qwen3-4B-Instruct-2507-4bit | 10 | 0 | 7 | 0 | 10 |
| Qwen3-1.7B-4bit | 0 | 0 | 0 | 0 | 0 |
| Phi-4-mini-instruct-4bit | 0 | 0 | 0 | 0 | 0 |
| DeepSeek-R1-Distill-Qwen-7B-4bit | 0 | 0 | 0 | 0 | — |
| gpt-oss-20b-MXFP4-Q4 | 0 | 0 | 0 | 0 | 0 |
