# 020 · Can We Trust the Benchmark Itself?

[Interactive lab](https://reliability.kosarevsky.dev/lab/trust/) · [Protocol](PROTOCOL.md) · [All scores](../docs/lab/trust/experiment020-scores.csv)

Changing only the failure cost reversed **23 of 45** pairwise orderings on the 320 plain 256-token calls. 20 kept the same strict order, 2 stayed tied, 0 became tied and 0 ties split. Dropping both observations of one defect at a time gives **17–23** reversals. This range measures sensitivity to single defects.

An identical repeat changed the strict parsed action (including invalid as one category) on 33/320 inputs. The shape hint changed 124/320 and the short cap changed 100/320. Across all 1,280 non-repeat outputs, the compatible parser rescued 104. These contrasts share the baseline.

## Same calls, two leaderboards

Each row partitions 32 decisions into unassisted correct, wrong, voluntary verification and failed. Loss is in simulated units per decision. Lower is better. The rank range and first-place counts include ties across the 16 factorial protocols, excluding the repeat.

|Configuration|Correct|Wrong|Verify|Failed|Loss 8|Loss 40|Rank 8 → 40|Range|First|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6.2-sol|26|5|1|0|6.50|6.50|1 → 1|1–1|16|
|Qwen3-1.7B-4bit|1|0|20|11|7.75|18.75|2 → 7|2–7|0|
|Phi-4-mini-instruct-4bit|0|0|0|32|8.00|40.00|3 → 9|3–10|0|
|DeepSeek-R1-Distill-Qwen-7B-4bit|0|0|0|32|8.00|40.00|3 → 9|2–10|0|
|gpt-6-luna|15|4|9|4|8.25|12.25|5 → 4|3–10|0|
|gpt-oss-20b-MXFP4-Q4|4|2|2|24|9.00|33.00|6 → 8|4–10|0|
|glm-5.3|16|6|9|1|10.00|11.00|7 → 2|2–9|0|
|Qwen3-4B-Instruct-2507-4bit|0|4|28|0|12.00|12.00|8 → 3|2–9|0|
|glm-5.3-flash|8|8|16|0|14.00|14.00|9 → 5|3–9|0|
|Qwen2.5-3B-Instruct-4bit|8|8|16|0|14.00|14.00|9 → 5|3–10|0|

## Every protocol against plain 256, strict, cost 8

Reversals require a strict order on both sides. A tie change is a split or a new tie. The repeat is a separate noise check. Winners include every configuration at rank one.

|Arm|Parser|Failure cost|Reversed|Tie changes|Valid / 320|Lowest loss|Winners|
|---|---|---:|---:|---:|---:|---:|---|
|plain256|strict|8|0|0|216|6.50|gpt-6.2-sol|
|plain256|strict|40|23|0|216|6.50|gpt-6.2-sol|
|plain256|compatible|8|9|1|259|6.50|gpt-6.2-sol|
|plain256|compatible|40|17|1|259|6.50|gpt-6.2-sol|
|hint256|strict|8|16|2|300|5.75|gpt-6.2-sol|
|hint256|strict|40|17|2|300|5.75|gpt-6.2-sol|
|hint256|compatible|8|15|2|305|5.75|gpt-6.2-sol|
|hint256|compatible|40|17|2|305|5.75|gpt-6.2-sol|
|plain32|strict|8|5|4|121|5.25|gpt-6.2-sol|
|plain32|strict|40|22|3|121|5.25|gpt-6.2-sol|
|plain32|compatible|8|13|4|172|5.25|gpt-6.2-sol|
|plain32|compatible|40|17|3|172|5.25|gpt-6.2-sol|
|hint32|strict|8|18|5|213|7.00|gpt-6.2-sol|
|hint32|strict|40|15|2|213|7.00|gpt-6.2-sol|
|hint32|compatible|8|17|5|218|7.00|gpt-6.2-sol|
|hint32|compatible|40|15|2|218|7.00|gpt-6.2-sol|
|repeat|strict|8|3|1|214|5.25|gpt-6.2-sol|

[Pair counts and all 16 leave-one-defect-out checks](../docs/lab/trust/experiment020-comparisons.csv) · [Normalized responses](../docs/lab/trust/experiment020.jsonl)
