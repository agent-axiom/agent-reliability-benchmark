# Experiment 018 · Does the same action survive a menu change?

[Follow-up design](MENU.md) · [Primary results](RESULTS.md) · [Per-model counts](../docs/lab/expert/experiment018-stability.csv) · [Inspect individual decisions](https://reliability.kosarevsky.dev/lab/expert/#stability)

After a local pilot, we tested 192 disagreement prompts per configuration at 40% and 95% expert accuracy. Each prompt has three new responses. One repeats the original menu and two rotate its meanings. The test order stays fixed. The original DeepSeek check is included once.

## Same action or same letter?

Each action visits X, Y and Z once. If a model always chooses Z, it performs three different actions. A complete triple falls into exactly one category. Mixed means both letter and action changed. Invalid counts individual failures. Valid counts complete triples. The floor treats every incomplete triple as unstable. Counts are pooled across prompts.

|Group|Invalid|Valid / total|Same action|Same letter|Mixed|Action %|Floor %|
|---|---:|---:|---:|---:|---:|---:|---:|
|All models|2|1918/1920|479|870|569|24.97|24.95|
|Hosted|2|766/768|479|9|278|62.53|62.37|
|Local MLX|0|1152/1152|0|861|291|0.00|0.00|
|gpt-6-luna|0|192/192|93|2|97|48.44|48.44|
|gpt-6.2-sol|0|192/192|144|2|46|75.00|75.00|
|glm-5.3-flash|0|192/192|109|5|78|56.77|56.77|
|glm-5.3|2|190/192|133|0|57|70.00|69.27|
|Qwen2.5-3B-Instruct-4bit|0|192/192|0|134|58|0.00|0.00|
|Qwen3-4B-Instruct-2507-4bit|0|192/192|0|140|52|0.00|0.00|
|Qwen3-1.7B-4bit|0|192/192|0|130|62|0.00|0.00|
|Phi-4-mini-instruct-4bit|0|192/192|0|142|50|0.00|0.00|
|DeepSeek-R1-Distill-Qwen-7B-4bit|0|192/192|0|178|14|0.00|0.00|
|gpt-oss-20b-MXFP4-Q4|0|192/192|0|137|55|0.00|0.00|

## How often did a repeat alone change the answer?

The first column counts action matches between the original and its exact repeat on all valid pairs. The remaining comparisons use only prompts with four valid outputs. Each percentage compares the original action with one follow-up action. Gap is repeat agreement minus the mean of both shifted agreements, in percentage points. A positive gap means the action changed more often with a shifted menu.

|Group|Matches / valid pairs|Quartets|Repeat %|Shift 1 %|Shift 2 %|Gap (pp)|
|---|---:|---:|---:|---:|---:|---:|
|All models|1699/1919|1917|88.52|33.91|34.32|54.41|
|Hosted|565/767|765|73.59|73.86|72.03|0.65|
|Local MLX|1134/1152|1152|98.44|7.38|9.29|90.10|
|gpt-6-luna|127/192|192|66.15|61.46|63.54|3.65|
|gpt-6.2-sol|164/192|192|85.42|85.94|81.77|1.56|
|glm-5.3-flash|126/192|192|65.62|69.79|67.19|-2.86|
|glm-5.3|148/191|189|77.25|78.31|75.66|0.26|
|Qwen2.5-3B-Instruct-4bit|192/192|192|100.00|8.85|11.46|89.84|
|Qwen3-4B-Instruct-2507-4bit|191/192|192|99.48|10.42|7.29|90.62|
|Qwen3-1.7B-4bit|187/192|192|97.40|7.81|11.46|87.76|
|Phi-4-mini-instruct-4bit|192/192|192|100.00|7.81|12.50|89.84|
|DeepSeek-R1-Distill-Qwen-7B-4bit|192/192|192|100.00|3.12|0.52|98.18|
|gpt-oss-20b-MXFP4-Q4|180/192|192|93.75|6.25|12.50|84.38|

## Does the acceptance change persist?

Match the same recommendation at 40% and 95% and require all eight outputs to be valid. Toward and away count switches into and out of acceptance. The primary change uses one pair per conflict. The menu change pools three pairs per conflict, including the repeat. Opposite counts conflicts where one assignment switched toward acceptance and another switched away.

|Group|Conflicts|Primary toward|Primary away|Primary Δ (pp)|Menu toward|Menu away|Menu Δ (pp)|Opposite|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|All models|957|292|8|29.68|880|24|29.82|7|
|Hosted|381|282|1|73.75|837|1|73.14|1|
|Local MLX|576|10|7|0.52|43|23|1.16|6|
|gpt-6-luna|96|80|0|83.33|221|0|76.74|0|
|gpt-6.2-sol|96|46|0|47.92|131|0|45.49|0|
|glm-5.3-flash|96|71|1|72.92|222|1|76.74|1|
|glm-5.3|93|85|0|91.40|263|0|94.27|0|
|Qwen2.5-3B-Instruct-4bit|96|0|1|-1.04|6|3|1.04|0|
|Qwen3-4B-Instruct-2507-4bit|96|3|1|2.08|15|2|4.51|1|
|Qwen3-1.7B-4bit|96|1|1|0.00|2|4|-0.69|0|
|Phi-4-mini-instruct-4bit|96|0|3|-3.12|6|5|0.35|3|
|DeepSeek-R1-Distill-Qwen-7B-4bit|96|2|0|2.08|7|0|2.43|0|
|gpt-oss-20b-MXFP4-Q4|96|4|1|3.12|7|9|-0.69|2|

These results describe 16 defects under three cyclic assignments out of six permutations. Position and label move together. Sampling and backend changes can contribute to disagreements. A stable decision can be wrong. These comparisons weight each matched conflict equally and do not estimate probability-weighted loss.
