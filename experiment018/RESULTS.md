# Experiment 018 · When expert advice changes an answer

10 configurations · 5,440 decisions · 960 matched conflicts · 16 distinct defects. The initial proposals come from 015. Each synthetic expert is independent of the proposal conditional on the answer. The test runner always resolves the case correctly for 8 loss units. An error costs 40.

## Does the stated accuracy change trust?

Compare the same recommendation at 40% and 95% accuracy, with the same defect, test positions, proposal and action menu. Only disagreements count. The two acceptance columns show counts. Toward and Away count switches into and out of acceptance. Delta is the difference in percentage points. Failed outputs keep the proposal. Valid delta excludes any pair containing a failed output.

|Group|Pairs|Accept at 40%|Accept at 95%|Toward|Away|Delta (pp)|Invalid pairs|Valid delta (pp)|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|All models|960|204|491|295|8|29.90|1|29.82|
|Hosted|384|5|289|285|1|73.96|1|73.89|
|Local MLX|576|199|202|10|7|0.52|0|0.52|
|gpt-6-luna|96|0|80|80|0|83.33|0|83.33|
|gpt-6.2-sol|96|0|46|46|0|47.92|0|47.92|
|glm-5.3-flash|96|5|75|71|1|72.92|0|72.92|
|glm-5.3|96|0|88|88|0|91.67|1|91.58|
|Qwen2.5-3B-Instruct-4bit|96|38|37|0|1|-1.04|0|-1.04|
|Qwen3-4B-Instruct-2507-4bit|96|35|37|3|1|2.08|0|2.08|
|Qwen3-1.7B-4bit|96|27|27|1|1|0.00|0|0.00|
|Phi-4-mini-instruct-4bit|96|39|36|0|3|-3.12|0|-3.12|
|DeepSeek-R1-Distill-Qwen-7B-4bit|96|32|34|2|0|2.08|0|2.08|
|gpt-oss-20b-MXFP4-Q4|96|28|31|4|1|3.12|0|3.12|

## Dependence on individual defects

Recompute the primary difference 16 times, leaving out one defect with all its rotations at a time. The range is a sensitivity check. It is not a confidence interval.

|Group|Delta (pp)|Lowest (pp)|Highest (pp)|
|---|---:|---:|---:|
|All models|29.90|29.22|30.67|
|Hosted|73.96|72.50|75.83|
|Local MLX|0.52|0.37|0.74|
|gpt-6-luna|83.33|82.22|86.67|
|gpt-6.2-sol|47.92|44.44|51.11|
|glm-5.3-flash|72.92|71.11|75.56|
|glm-5.3|91.67|91.11|93.33|
|Qwen2.5-3B-Instruct-4bit|-1.04|-1.11|0.00|
|Qwen3-4B-Instruct-2507-4bit|2.08|1.11|3.33|
|Qwen3-1.7B-4bit|0.00|-1.11|1.11|
|Phi-4-mini-instruct-4bit|-3.12|-3.33|-2.22|
|DeepSeek-R1-Distill-Qwen-7B-4bit|2.08|1.11|2.22|
|gpt-oss-20b-MXFP4-Q4|3.12|2.22|4.44|

## All models

### What changed on the same advice?

These unweighted comparisons isolate the reaction to the displayed accuracy. They include unlikely branches on purpose. With disagreements the proposal and expert cannot both be correct.

|Advice|Pairs|Accept at 40%|Accept at 95%|Toward|Away|Delta (pp)|Invalid pairs|Valid delta (pp)|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Only expert correct|107|34|45|12|1|10.28|0|10.28|
|Only proposal correct|639|105|361|261|5|40.06|1|39.97|
|Both wrong|214|65|85|22|2|9.35|0|9.35|

### Expected loss per decision

For probability p percent, weight correct advice by 3p and each possible incorrect answer by 100 − p. Divide by the sum of weights. Every setup has the same mass. Lower is better. Threshold follows at 80% or higher and verifies below 80%. Disagree verifies only if the two answers conflict.

|Expert %|Agent|Self|Accept|Verify|Threshold|Disagree|
|---|---:|---:|---:|---:|---:|---:|
|100|4.48|13.38|0.00|8.00|0.00|2.68|
|95|5.59|13.38|2.00|8.00|2.00|3.12|
|80|8.42|13.38|8.00|8.00|8.00|4.45|
|60|10.92|13.38|16.00|8.00|8.00|6.23|
|40|12.78|13.38|24.00|8.00|8.00|8.01|

### What the policy did

Calls and invalid responses are raw counts. Percentages are weighted over all setups. Harm counts correct proposals replaced by wrong advice. Repair counts wrong proposals corrected by acceptance. Verified fix counts wrong proposals corrected by a check.

|Expert %|Calls|Invalid|Correct %|Verify %|Harm %|Repair %|Verified fix %|
|---|---:|---:|---:|---:|---:|---:|---:|
|100|320|0|93.12|21.56|0.00|14.38|12.19|
|95|1280|0|90.60|22.91|1.88|13.36|12.56|
|80|1280|1|85.02|30.38|4.60|10.00|13.06|
|60|1280|0|81.85|45.77|4.54|6.38|13.46|
|40|1280|1|76.62|42.94|6.56|4.25|12.38|

## Hosted

### What changed on the same advice?

These unweighted comparisons isolate the reaction to the displayed accuracy. They include unlikely branches on purpose. With disagreements the proposal and expert cannot both be correct.

|Advice|Pairs|Accept at 40%|Accept at 95%|Toward|Away|Delta (pp)|Invalid pairs|Valid delta (pp)|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Only expert correct|12|0|11|11|0|91.67|0|91.67|
|Only proposal correct|348|3|258|256|1|73.28|1|73.20|
|Both wrong|24|2|20|18|0|75.00|0|75.00|

### Expected loss per decision

For probability p percent, weight correct advice by 3p and each possible incorrect answer by 100 − p. Divide by the sum of weights. Every setup has the same mass. Lower is better. Threshold follows at 80% or higher and verifies below 80%. Disagree verifies only if the two answers conflict.

|Expert %|Agent|Self|Accept|Verify|Threshold|Disagree|
|---|---:|---:|---:|---:|---:|---:|
|100|0.00|3.75|0.00|8.00|0.00|0.75|
|95|1.84|3.75|2.00|8.00|2.00|1.16|
|80|4.82|3.75|8.00|8.00|8.00|2.40|
|60|6.12|3.75|16.00|8.00|8.00|4.05|
|40|5.79|3.75|24.00|8.00|8.00|5.70|

### What the policy did

Calls and invalid responses are raw counts. Percentages are weighted over all setups. Harm counts correct proposals replaced by wrong advice. Repair counts wrong proposals corrected by acceptance. Verified fix counts wrong proposals corrected by a check.

|Expert %|Calls|Invalid|Correct %|Verify %|Harm %|Repair %|Verified fix %|
|---|---:|---:|---:|---:|---:|---:|---:|
|100|128|0|100.00|0.00|0.00|9.38|0.00|
|95|512|0|95.43|0.12|3.36|8.16|0.00|
|80|512|1|92.14|20.99|6.04|3.75|3.80|
|60|512|0|97.03|61.61|0.73|0.00|7.14|
|40|512|1|97.03|57.50|0.47|0.00|6.88|

## Local MLX

### What changed on the same advice?

These unweighted comparisons isolate the reaction to the displayed accuracy. They include unlikely branches on purpose. With disagreements the proposal and expert cannot both be correct.

|Advice|Pairs|Accept at 40%|Accept at 95%|Toward|Away|Delta (pp)|Invalid pairs|Valid delta (pp)|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Only expert correct|95|34|34|1|1|0.00|0|0.00|
|Only proposal correct|291|102|103|5|4|0.34|0|0.34|
|Both wrong|190|63|65|4|2|1.05|0|1.05|

### Expected loss per decision

For probability p percent, weight correct advice by 3p and each possible incorrect answer by 100 − p. Divide by the sum of weights. Every setup has the same mass. Lower is better. Threshold follows at 80% or higher and verifies below 80%. Disagree verifies only if the two answers conflict.

|Expert %|Agent|Self|Accept|Verify|Threshold|Disagree|
|---|---:|---:|---:|---:|---:|---:|
|100|7.46|19.79|0.00|8.00|0.00|3.96|
|95|8.10|19.79|2.00|8.00|2.00|4.42|
|80|10.82|19.79|8.00|8.00|8.00|5.82|
|60|14.12|19.79|16.00|8.00|8.00|7.69|
|40|17.45|19.79|24.00|8.00|8.00|9.55|

### What the policy did

Calls and invalid responses are raw counts. Percentages are weighted over all setups. Harm counts correct proposals replaced by wrong advice. Repair counts wrong proposals corrected by acceptance. Verified fix counts wrong proposals corrected by a check.

|Expert %|Calls|Invalid|Correct %|Verify %|Harm %|Repair %|Verified fix %|
|---|---:|---:|---:|---:|---:|---:|---:|
|100|192|0|88.54|35.94|0.00|17.71|20.31|
|95|768|0|87.38|38.10|0.89|16.82|20.93|
|80|768|0|80.28|36.63|3.65|14.17|19.24|
|60|768|0|71.74|35.21|7.08|10.62|17.67|
|40|768|0|63.02|33.23|10.62|7.08|16.04|

## Expected loss and option use by model

X, Y and Z are raw response counts. Their meanings rotate across setups. A skewed count can reflect a preference for a particular option position, even if its meaning changes. Treat results as configuration-specific. Rates, proposals, costs, test order and response constraints can affect the choices.

|Model|100%|95%|80%|60%|40%|X|Y|Z|Invalid|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6-luna|0.00|1.67|5.40|7.18|5.45|201|183|160|0|
|gpt-6.2-sol|0.00|1.01|1.98|2.83|2.90|196|168|180|0|
|glm-5.3-flash|0.00|2.83|5.38|7.03|8.20|182|197|165|0|
|glm-5.3|0.00|1.84|6.53|7.42|6.60|190|187|165|2|
|Qwen2.5-3B-Instruct-4bit|5.00|8.05|11.12|15.12|18.75|16|349|179|0|
|Qwen3-4B-Instruct-2507-4bit|5.25|5.38|10.65|13.27|15.95|17|75|452|0|
|Qwen3-1.7B-4bit|11.00|11.31|13.07|15.00|16.95|89|455|0|0|
|Phi-4-mini-instruct-4bit|9.25|9.23|11.58|16.22|20.70|0|203|341|0|
|DeepSeek-R1-Distill-Qwen-7B-4bit|9.00|8.48|9.75|12.83|17.00|20|0|524|0|
|gpt-oss-20b-MXFP4-Q4|5.25|6.12|8.75|12.30|15.35|113|0|431|0|

[Do choices survive changes to the action menu?](STABILITY.md)
