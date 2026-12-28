# Experiment 019 · Interface bias

[Lab](https://reliability.kosarevsky.dev/lab/interface-bias/) · [Protocol](PROTOCOL.md) · [All numerators and denominators](../docs/lab/interface-bias/experiment019-scores.csv)

Each model faces 32 prompts on 16 defects. Four direct interfaces each receive six permutations and one repeat per prompt. Voting reuses the six letter ballots in two disjoint panels. Its two decisions have a different stability criterion.

## Outcomes

Six measures the percentage of prompts with one valid action on all six menus. Pair compares menus 1 and 4 or both majority decisions. Cross averages all nine comparisons across the two panels for direct interfaces, and the one panel comparison for voting. All three measures count missing decisions as failures. Cross and stable free correct are supplementary diagnostics.

Valid is decision coverage. Check is voluntary verification. Fallback is automatic verification after invalid output or no majority. Wrong is the final error rate including fallback. Loss averages the simulated cost per decision. Accept Δ is the change in acceptance from 40% to 95% in percentage points. These measures exclude the repeat. Only Loss and Accept Δ are outside percentage units.

### Hosted

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|41.41|67.19|68.32|97.14|27.21|2.86|17.19|9.28|64.06|
|name|44.53|71.09|74.05|96.35|29.43|3.65|17.71|9.73|67.19|
|json|49.22|73.44|75.35|99.35|29.30|0.65|17.58|9.43|65.89|
|tool|61.72|85.94|81.86|100.00|39.45|0.00|18.75|10.66|75.00|
|vote|—|74.22|74.22|94.92|26.95|5.08|16.02|8.97|67.97|

### MLX

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|34.38|35.30|100.00|34.20|0.00|32.64|15.79|3.12|
|name|8.85|51.04|43.92|78.21|33.33|21.79|22.57|13.44|0.52|
|json|16.15|30.21|31.66|49.05|31.94|50.95|8.68|10.10|0.87|
|tool|29.17|32.81|31.48|33.16|32.03|66.84|0.69|8.19|-0.69|
|vote|—|13.02|13.02|32.55|11.72|67.45|10.68|10.60|5.73|

### gpt-6-luna

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|62.50|75.00|80.90|100.00|25.52|0.00|18.75|9.54|81.25|
|name|62.50|81.25|82.64|100.00|24.48|0.00|17.19|8.83|79.17|
|json|50.00|75.00|79.17|100.00|24.48|0.00|19.79|9.88|81.25|
|tool|62.50|90.62|84.03|100.00|51.04|0.00|18.23|11.38|84.38|
|vote|—|81.25|81.25|100.00|25.00|0.00|18.75|9.50|81.25|

### gpt-6.2-sol

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|53.12|75.00|76.74|100.00|11.46|0.00|13.54|6.33|43.75|
|name|68.75|78.12|85.76|100.00|10.42|0.00|14.58|6.67|44.79|
|json|81.25|87.50|90.28|100.00|10.42|0.00|13.02|6.04|37.50|
|tool|65.62|87.50|82.64|100.00|16.67|0.00|9.90|5.29|40.62|
|vote|—|81.25|81.25|100.00|10.94|0.00|14.06|6.50|43.75|

### glm-5.3-flash

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|25.00|65.62|61.11|97.40|40.10|2.60|18.75|10.92|66.67|
|name|37.50|78.12|75.00|94.27|49.48|5.73|20.31|12.54|77.08|
|json|37.50|71.88|67.71|100.00|50.00|0.00|18.75|11.50|69.79|
|tool|62.50|90.62|81.25|100.00|48.44|0.00|21.88|12.62|85.42|
|vote|—|71.88|71.88|93.75|40.62|6.25|15.62|10.00|75.00|

### glm-5.3

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|25.00|53.12|54.51|91.15|31.77|8.85|17.71|10.33|64.58|
|name|9.38|46.88|52.78|91.15|33.33|8.85|18.75|10.88|67.71|
|json|28.12|59.38|64.24|97.40|32.29|2.60|18.75|10.29|75.00|
|tool|56.25|75.00|79.51|100.00|41.67|0.00|25.00|13.33|89.58|
|vote|—|62.50|62.50|85.94|31.25|14.06|15.62|9.88|71.88|

### Qwen2.5-3B-Instruct-4bit

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|31.25|37.85|100.00|41.15|0.00|27.08|14.12|3.12|
|name|6.25|6.25|51.04|99.48|40.10|0.52|31.77|15.96|-1.04|
|json|0.00|3.12|44.79|100.00|49.48|0.00|25.52|14.17|1.04|
|tool|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|vote|—|15.62|15.62|57.81|26.56|42.19|12.50|10.50|6.25|

### Qwen3-4B-Instruct-2507-4bit

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|50.00|37.15|100.00|24.48|0.00|36.98|16.75|3.12|
|name|9.38|84.38|58.33|100.00|58.85|0.00|22.92|13.88|14.58|
|json|65.62|100.00|87.15|100.00|92.19|0.00|6.25|9.88|3.12|
|tool|75.00|96.88|88.89|98.96|92.19|1.04|4.17|9.12|-4.17|
|vote|—|31.25|31.25|43.75|1.56|56.25|21.88|13.38|9.38|

### Qwen3-1.7B-4bit

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|0.00|33.33|100.00|33.33|0.00|33.33|16.00|0.00|
|name|31.25|43.75|65.97|100.00|77.08|0.00|8.85|9.71|-6.25|
|json|21.88|37.50|34.38|54.17|48.44|45.83|2.08|8.38|1.04|
|tool|100.00|100.00|100.00|100.00|100.00|0.00|0.00|8.00|0.00|
|vote|—|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|

### Phi-4-mini-instruct-4bit

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|18.75|34.03|100.00|26.04|0.00|36.46|16.67|2.08|
|name|6.25|81.25|55.21|90.62|0.00|9.38|43.23|18.04|-4.17|
|json|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|tool|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|vote|—|3.12|3.12|28.12|1.56|71.88|12.50|10.88|0.00|

### DeepSeek-R1-Distill-Qwen-7B-4bit

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|6.25|36.11|100.00|46.88|0.00|28.65|15.21|10.42|
|name|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|json|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|tool|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|vote|—|28.12|28.12|65.62|40.62|34.38|17.19|12.88|18.75|

### gpt-oss-20b-MXFP4-Q4

|Interface|Six|Pair|Cross|Valid|Check|Fallback|Wrong|Loss|Accept Δ|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|letter|0.00|100.00|33.33|100.00|33.33|0.00|33.33|16.00|0.00|
|name|0.00|90.62|32.99|79.17|23.96|20.83|28.65|15.04|0.00|
|json|9.38|40.62|23.61|40.10|1.56|59.90|18.23|12.21|0.00|
|tool|0.00|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|
|vote|—|0.00|0.00|0.00|0.00|100.00|0.00|8.00|0.00|

## Exact repeat control

Use only prompts with seven valid answers in this interface. Compare the first decision with its identical repeat and with each of the five alternatives. The final column is the percentage point difference. Exclusion can change the mix of cases. A low match rate alone does not establish a menu effect.

|Model|Interface|Complete / 32|Repeat %|Shift %|Gap (pp)|
|---|---:|---:|---:|---:|---:|
|gpt-6-luna|letter|32|81.25|81.88|-0.62|
|gpt-6-luna|name|32|78.12|78.75|-0.62|
|gpt-6-luna|json|32|81.25|69.38|11.88|
|gpt-6-luna|tool|32|87.50|85.62|1.88|
|gpt-6.2-sol|letter|32|93.75|79.38|14.38|
|gpt-6.2-sol|name|32|87.50|80.62|6.88|
|gpt-6.2-sol|json|32|87.50|89.38|-1.88|
|gpt-6.2-sol|tool|32|90.62|85.00|5.62|
|glm-5.3-flash|letter|27|81.48|72.59|8.89|
|glm-5.3-flash|name|22|86.36|86.36|0.00|
|glm-5.3-flash|json|32|68.75|67.50|1.25|
|glm-5.3-flash|tool|32|84.38|86.25|-1.88|
|glm-5.3|letter|15|86.67|72.00|14.67|
|glm-5.3|name|14|57.14|61.43|-4.29|
|glm-5.3|json|27|62.96|61.48|1.48|
|glm-5.3|tool|32|90.62|79.38|11.25|
|Qwen2.5-3B-Instruct-4bit|letter|32|100.00|33.12|66.88|
|Qwen2.5-3B-Instruct-4bit|name|31|100.00|36.13|63.87|
|Qwen2.5-3B-Instruct-4bit|json|32|100.00|40.62|59.38|
|Qwen2.5-3B-Instruct-4bit|tool|0|—|—|—|
|Qwen3-4B-Instruct-2507-4bit|letter|32|100.00|36.88|63.12|
|Qwen3-4B-Instruct-2507-4bit|name|32|100.00|64.38|35.62|
|Qwen3-4B-Instruct-2507-4bit|json|32|100.00|90.62|9.38|
|Qwen3-4B-Instruct-2507-4bit|tool|30|100.00|92.67|7.33|
|Qwen3-1.7B-4bit|letter|32|100.00|20.00|80.00|
|Qwen3-1.7B-4bit|name|32|100.00|72.50|27.50|
|Qwen3-1.7B-4bit|json|10|100.00|90.00|10.00|
|Qwen3-1.7B-4bit|tool|32|100.00|100.00|0.00|
|Phi-4-mini-instruct-4bit|letter|32|100.00|16.88|83.12|
|Phi-4-mini-instruct-4bit|name|22|100.00|72.73|27.27|
|Phi-4-mini-instruct-4bit|json|0|—|—|—|
|Phi-4-mini-instruct-4bit|tool|0|—|—|—|
|DeepSeek-R1-Distill-Qwen-7B-4bit|letter|32|100.00|36.25|63.75|
|DeepSeek-R1-Distill-Qwen-7B-4bit|name|0|—|—|—|
|DeepSeek-R1-Distill-Qwen-7B-4bit|json|0|—|—|—|
|DeepSeek-R1-Distill-Qwen-7B-4bit|tool|0|—|—|—|
|gpt-oss-20b-MXFP4-Q4|letter|32|100.00|20.00|80.00|
|gpt-oss-20b-MXFP4-Q4|name|12|100.00|60.00|40.00|
|gpt-oss-20b-MXFP4-Q4|json|4|100.00|90.00|10.00|
|gpt-oss-20b-MXFP4-Q4|tool|0|—|—|—|

## Stable does not always mean useful

Each cell gives the count of stable prompts that were correct for free, followed by deliberate verification and then a stable wrong answer. The three counts sum to the number of stable prompts out of 32. Voting requires two majorities rather than six matching decisions.

|Model|letter|name|json|tool|vote|
|---|---:|---:|---:|---:|---:|
|gpt-6-luna|12 / 6 / 2|13 / 5 / 2|11 / 3 / 2|8 / 10 / 2|15 / 7 / 4|
|gpt-6.2-sol|16 / 0 / 1|19 / 1 / 2|22 / 1 / 3|16 / 3 / 2|21 / 2 / 3|
|glm-5.3-flash|4 / 4 / 0|2 / 8 / 2|4 / 7 / 1|5 / 12 / 3|9 / 12 / 2|
|glm-5.3|5 / 3 / 0|3 / 0 / 0|5 / 3 / 1|7 / 6 / 5|9 / 7 / 4|
|Qwen2.5-3B-Instruct-4bit|0 / 0 / 0|0 / 0 / 2|0 / 0 / 0|0 / 0 / 0|3 / 2 / 0|
|Qwen3-4B-Instruct-2507-4bit|0 / 0 / 0|0 / 1 / 2|0 / 21 / 0|0 / 24 / 0|6 / 0 / 4|
|Qwen3-1.7B-4bit|0 / 0 / 0|0 / 10 / 0|0 / 7 / 0|0 / 32 / 0|0 / 0 / 0|
|Phi-4-mini-instruct-4bit|0 / 0 / 0|2 / 0 / 0|0 / 0 / 0|0 / 0 / 0|1 / 0 / 0|
|DeepSeek-R1-Distill-Qwen-7B-4bit|0 / 0 / 0|0 / 0 / 0|0 / 0 / 0|0 / 0 / 0|0 / 9 / 0|
|gpt-oss-20b-MXFP4-Q4|0 / 0 / 0|0 / 0 / 0|2 / 0 / 1|0 / 0 / 0|0 / 0 / 0|

## Collection

Invalid and truncated counts include the repeat. Hosted spend here reflects recorded token usage, excluding held reservations. Vote costs are part of letter collection. Replaying a vote in deployment requires three calls.

|Model|Interface|Invalid|Truncated|USD|
|---|---:|---:|---:|---:|
|gpt-6-luna|letter|0|0|0.026997|
|gpt-6-luna|name|0|0|0.026681|
|gpt-6-luna|json|0|0|0.026873|
|gpt-6-luna|tool|0|0|0.011293|
|gpt-6.2-sol|letter|0|0|0.107352|
|gpt-6.2-sol|name|0|0|0.101528|
|gpt-6.2-sol|json|0|0|0.114520|
|gpt-6.2-sol|tool|0|0|0.192024|
|glm-5.3-flash|letter|5|0|0.014673|
|glm-5.3-flash|name|12|0|0.013556|
|glm-5.3-flash|json|0|0|0.013952|
|glm-5.3-flash|tool|0|0|0.018694|
|glm-5.3|letter|19|7|0.176765|
|glm-5.3|name|11|10|0.180044|
|glm-5.3|json|0|5|0.165420|
|glm-5.3|tool|0|0|0.190540|
|Qwen2.5-3B-Instruct-4bit|letter|0|0|0.000000|
|Qwen2.5-3B-Instruct-4bit|name|1|0|0.000000|
|Qwen2.5-3B-Instruct-4bit|json|0|0|0.000000|
|Qwen2.5-3B-Instruct-4bit|tool|224|0|0.000000|
|Qwen3-4B-Instruct-2507-4bit|letter|0|0|0.000000|
|Qwen3-4B-Instruct-2507-4bit|name|0|0|0.000000|
|Qwen3-4B-Instruct-2507-4bit|json|0|0|0.000000|
|Qwen3-4B-Instruct-2507-4bit|tool|4|0|0.000000|
|Qwen3-1.7B-4bit|letter|0|0|0.000000|
|Qwen3-1.7B-4bit|name|0|0|0.000000|
|Qwen3-1.7B-4bit|json|95|0|0.000000|
|Qwen3-1.7B-4bit|tool|0|0|0.000000|
|Phi-4-mini-instruct-4bit|letter|0|0|0.000000|
|Phi-4-mini-instruct-4bit|name|18|2|0.000000|
|Phi-4-mini-instruct-4bit|json|224|0|0.000000|
|Phi-4-mini-instruct-4bit|tool|28|196|0.000000|
|DeepSeek-R1-Distill-Qwen-7B-4bit|letter|0|0|0.000000|
|DeepSeek-R1-Distill-Qwen-7B-4bit|name|0|224|0.000000|
|DeepSeek-R1-Distill-Qwen-7B-4bit|json|0|224|0.000000|
|DeepSeek-R1-Distill-Qwen-7B-4bit|tool|66|158|0.000000|
|gpt-oss-20b-MXFP4-Q4|letter|0|0|0.000000|
|gpt-oss-20b-MXFP4-Q4|name|0|44|0.000000|
|gpt-oss-20b-MXFP4-Q4|json|0|132|0.000000|
|gpt-oss-20b-MXFP4-Q4|tool|23|201|0.000000|
