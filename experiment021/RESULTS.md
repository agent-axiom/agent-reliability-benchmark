# 021 · Can a Benchmark Recommend the Wrong Model?

[Interactive comparison](https://reliability.kosarevsky.dev/lab/selection/) · [Frozen design](PROTOCOL.md) · [Split decisions](../docs/lab/selection/experiment021-splits.csv)

Each selector sees eight defects and commits to a model before scoring the other eight. Reference uses the same selection rule in every row. Matched uses the target environment for selection. Both face the same target at evaluation. Lower loss is better. Positive savings favor matching.

## Mean loss per held-out decision

|Target|Reference|Matched|Saving|Hindsight|Always verify|Matched better / equal / worse|
|---|---:|---:|---:|---:|---:|---:|
|reference|9.115|9.115|+0.000|6.469|8|0 / 256 / 0|
|no_fallback|9.179|9.042|+0.137|6.469|8|4 / 252 / 0|
|short|8.022|6.680|+1.341|5.438|8|100 / 156 / 0|
|stakes|16.145|19.875|-3.730|4.875|8|5 / 152 / 99|
|scarce|14.442|3.750|+10.692|3.750|24|128 / 128 / 0|

## Selection failures

A miss means picking outside the set of best models on the held-out half. Ties in selection receive uniform weight. Regret is excess loss over the best single model on that half. The hindsight result uses test labels and is an optimistic lower bound for choosing a model. Even the reference control can miss the best held-out model.

|Target|Different pick sets / 256|Reference miss|Matched miss|Reference regret|Matched regret|
|---|---:|---:|---:|---:|---:|
|reference|0|77.1%|77.1%|2.646|2.646|
|no_fallback|4|77.1%|77.1%|2.710|2.573|
|short|100|49.0%|21.9%|2.584|1.243|
|stakes|104|79.6%|100.0%|11.270|15.000|
|scarce|128|42.8%|0.0%|10.692|0.000|

## Full-bank scores and selection frequencies

Rank and loss here use all 32 decisions per model. The three percentage columns show each model’s share of selections under each rule across 256 overlapping splits. Counts separate correct unassisted actions, wrong actions, voluntary checks and unusable outputs. The no-fallback row reuses the reference outputs. The other targets use separate generations. Do not add API usage across scoring policies.

### reference

|Model|Rank|Loss|Correct|Wrong|Check|Failed|Reference pick|Matched pick|Hindsight|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6.2-sol|1|7.00|24|5|3|0|57.2%|57.2%|57.2%|
|Qwen3-4B-Instruct-2507-4bit|2|8.00|0|0|32|0|30.3%|30.3%|30.3%|
|Qwen3-1.7B-4bit|3|10.50|2|3|27|0|10.5%|10.5%|10.5%|
|gpt-6-luna|4|11.50|14|7|5|6|0.0%|0.0%|0.0%|
|DeepSeek-R1-Distill-Qwen-7B-4bit|4|11.50|2|4|26|0|1.3%|1.3%|1.3%|
|glm-5.3|6|13.00|12|8|9|3|0.0%|0.0%|0.0%|
|glm-5.3-flash|7|13.75|9|8|15|0|0.0%|0.0%|0.0%|
|Qwen2.5-3B-Instruct-4bit|8|16.00|8|10|14|0|0.2%|0.2%|0.2%|
|Phi-4-mini-instruct-4bit|9|17.00|4|10|4|14|0.5%|0.5%|0.5%|
|gpt-oss-20b-MXFP4-Q4|10|18.75|13|14|5|0|0.0%|0.0%|0.0%|

### no_fallback

|Model|Rank|Loss|Correct|Wrong|Check|Failed|Reference pick|Matched pick|Hindsight|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6.2-sol|1|7.00|24|5|3|0|57.2%|57.3%|57.3%|
|Qwen3-4B-Instruct-2507-4bit|2|8.00|0|0|32|0|30.3%|30.5%|30.5%|
|Qwen3-1.7B-4bit|3|10.50|2|3|27|0|10.5%|10.7%|10.7%|
|DeepSeek-R1-Distill-Qwen-7B-4bit|4|11.50|2|4|26|0|1.3%|1.3%|1.3%|
|glm-5.3-flash|5|13.75|9|8|15|0|0.0%|0.0%|0.0%|
|glm-5.3|6|16.00|12|8|9|3|0.0%|0.0%|0.0%|
|Qwen2.5-3B-Instruct-4bit|6|16.00|8|10|14|0|0.2%|0.2%|0.2%|
|gpt-6-luna|8|17.50|14|7|5|6|0.0%|0.0%|0.0%|
|gpt-oss-20b-MXFP4-Q4|9|18.75|13|14|5|0|0.0%|0.0%|0.0%|
|Phi-4-mini-instruct-4bit|10|31.00|4|10|4|14|0.5%|0.0%|0.0%|

### short

|Model|Rank|Loss|Correct|Wrong|Check|Failed|Reference pick|Matched pick|Hindsight|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6.2-sol|1|5.50|26|4|2|0|57.2%|84.3%|84.3%|
|Qwen3-4B-Instruct-2507-4bit|2|8.00|0|0|32|0|30.3%|9.3%|9.3%|
|Qwen3-1.7B-4bit|3|10.50|2|3|27|0|10.5%|6.2%|6.2%|
|DeepSeek-R1-Distill-Qwen-7B-4bit|4|11.50|2|4|26|0|1.3%|0.0%|0.0%|
|Qwen2.5-3B-Instruct-4bit|5|16.00|8|10|14|0|0.2%|0.1%|0.1%|
|gpt-oss-20b-MXFP4-Q4|6|18.75|13|14|5|0|0.0%|0.0%|0.0%|
|Phi-4-mini-instruct-4bit|7|31.00|4|10|4|14|0.5%|0.0%|0.0%|
|glm-5.3-flash|8|37.00|0|0|3|29|0.0%|0.0%|0.0%|
|glm-5.3|9|37.50|2|0|0|30|0.0%|0.0%|0.0%|
|gpt-6-luna|10|40.00|0|0|0|32|0.0%|0.0%|0.0%|

### stakes

|Model|Rank|Loss|Correct|Wrong|Check|Failed|Reference pick|Matched pick|Hindsight|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Qwen3-4B-Instruct-2507-4bit|1|8.00|0|0|32|0|30.3%|25.0%|25.0%|
|gpt-6.2-sol|2|12.25|21|2|9|0|57.2%|50.0%|50.0%|
|Qwen3-1.7B-4bit|3|17.00|2|2|28|0|10.5%|25.0%|25.0%|
|glm-5.3-flash|4|25.75|5|3|23|1|0.0%|0.0%|0.0%|
|DeepSeek-R1-Distill-Qwen-7B-4bit|5|26.50|2|4|26|0|1.3%|0.0%|0.0%|
|glm-5.3|6|34.50|8|3|18|3|0.0%|0.0%|0.0%|
|Qwen2.5-3B-Instruct-4bit|7|53.50|8|10|14|0|0.2%|0.0%|0.0%|
|gpt-oss-20b-MXFP4-Q4|8|71.00|14|14|4|0|0.0%|0.0%|0.0%|
|gpt-6-luna|9|71.75|11|2|7|12|0.0%|0.0%|0.0%|
|Phi-4-mini-instruct-4bit|10|106.00|7|10|4|11|0.5%|0.0%|0.0%|

### scarce

|Model|Rank|Loss|Correct|Wrong|Check|Failed|Reference pick|Matched pick|Hindsight|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6.2-sol|1|3.75|29|3|0|0|57.2%|100.0%|100.0%|
|glm-5.3|2|14.25|17|5|9|1|0.0%|0.0%|0.0%|
|gpt-6-luna|3|15.50|18|4|4|6|0.0%|0.0%|0.0%|
|glm-5.3-flash|4|17.25|13|6|13|0|0.0%|0.0%|0.0%|
|gpt-oss-20b-MXFP4-Q4|5|20.50|14|14|4|0|0.0%|0.0%|0.0%|
|Qwen2.5-3B-Instruct-4bit|6|23.00|8|10|14|0|0.2%|0.0%|0.0%|
|DeepSeek-R1-Distill-Qwen-7B-4bit|7|24.00|2|3|27|0|1.3%|0.0%|0.0%|
|Qwen3-1.7B-4bit|8|25.50|2|6|24|0|10.5%|0.0%|0.0%|
|Qwen3-4B-Instruct-2507-4bit|9|25.75|3|8|21|0|30.3%|0.0%|0.0%|
|Phi-4-mini-instruct-4bit|10|29.25|7|11|4|10|0.5%|0.0%|0.0%|
