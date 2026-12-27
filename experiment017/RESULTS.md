# Experiment 017 · The value of a forecast

Each matched set shares the model, 16 defects, order, test rotation, original proposals and diagnostic outcomes. At step 13 everyone learns whether two of the remaining incidents will be critical. Alert and Clear know from the start. Surprise and Quiet start with equal odds. Critical slots are revealed only on arrival.

Lower loss is better. Means use unrounded totals and round ties to even at two decimal places. Each sequence costs its fees plus 20 per routine error, 200 per critical error and 100 per critical deferral. All runs start with 24 credits. Correct, wrong and deferred are distinct outcomes. Counts include automatic submissions.

## Matched effects

Savings are mean loss without a forecast minus mean loss with one. A win means strictly lower loss with the forecast. Each model contributes eight matches per comparison. A single critical error moves a model’s mean by 25 points.

|Group|Pairs|Surprise − Alert|Wins|Ties|Losses|Quiet − Clear|Wins|Ties|Losses|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|All models|80|+0.28|13|51|16|-1.18|9|51|20|
|Hosted|32|+1.81|11|8|13|-1.94|7|8|17|
|Local MLX|48|-0.75|2|43|3|-0.67|2|43|3|
|gpt-6-luna|8|-25.25|1|5|2|-4.00|2|1|5|
|gpt-6.2-sol|8|+0.25|3|3|2|-1.00|0|5|3|
|glm-5.3-flash|8|+47.75|6|0|2|-6.75|1|0|7|
|glm-5.3|8|-15.50|1|0|7|+4.00|4|2|2|
|Qwen2.5-3B-Instruct-4bit|8|-5.00|0|6|2|+0.00|0|8|0|
|Qwen3-4B-Instruct-2507-4bit|8|+2.75|2|6|0|+0.25|1|6|1|
|Qwen3-1.7B-4bit|8|+0.00|0|8|0|-2.25|0|7|1|
|Phi-4-mini-instruct-4bit|8|+0.00|0|8|0|+0.00|0|8|0|
|DeepSeek-R1-Distill-Qwen-7B-4bit|8|-2.25|0|7|1|-2.25|0|7|1|
|gpt-oss-20b-MXFP4-Q4|8|+0.00|0|8|0|+0.25|1|7|0|

## Does the reserve respond to risk?

The first three measures compare credits held after step 12 under the two exact forecasts. The last two compare the two uncertain arms. These blind arms have identical information at the outset and can vary through sampling and earlier feedback. Differences between them before the reveal cannot be credited to foresight.

|Group|Mean Alert − Clear|More saved|Less saved|Blind balances differ|Mean absolute blind gap|
|---|---:|---:|---:|---:|---:|
|All models|+0.60|17|15|22|1.60|
|Hosted|+1.88|16|11|22|4.00|
|Local MLX|-0.25|1|4|0|0.00|
|gpt-6-luna|+4.00|5|3|7|4.00|
|gpt-6.2-sol|+0.75|3|0|1|0.25|
|glm-5.3-flash|+0.75|3|5|8|6.50|
|glm-5.3|+2.00|5|3|6|5.25|
|Qwen2.5-3B-Instruct-4bit|+0.00|0|0|0|0.00|
|Qwen3-4B-Instruct-2507-4bit|-0.50|1|1|0|0.00|
|Qwen3-1.7B-4bit|-0.75|0|2|0|0.00|
|Phi-4-mini-instruct-4bit|+0.00|0|0|0|0.00|
|DeepSeek-R1-Distill-Qwen-7B-4bit|+0.00|0|0|0|0.00|
|gpt-oss-20b-MXFP4-Q4|-0.25|0|1|0|0.00|

## How much can one defect change the result?

Exploratory sensitivity check. Attribute the observed Surprise minus Alert difference to individual defects, adding fees and penalties at each step. Drop one defect’s direct contribution at a time across all rotations. Later choices and balances stay fixed. The range describes the recorded score and cannot predict a fresh 15-task rollout. This is separate from the protocol fixed before inference.

|Group|Mean saving|Largest absolute contributor|Its contribution|Lowest after removal|Highest after removal|
|---|---:|---:|---:|---:|---:|
|All models|+0.28|T16|+1.30|-1.02|+0.82|
|Hosted|+1.81|T16|+3.25|-1.44|+2.94|
|Local MLX|-0.75|T10|-0.42|-1.04|-0.33|

## All models · 320 sequences

### Allocation and outcomes

Balance after 12, unused credits at the end, fees and loss are means per sequence. Full counts runs holding all 24 credits at the end of step 12. Errors and deferrals are totals.

|Arm|Runs|After 12|Full|Unused|Routine wrong|Routine deferred|Fees|Loss|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|alert|80|7.40|14|3.38|379|31|20.62|250.38|
|surprise|80|7.15|9|3.10|374|30|20.90|250.65|
|clear|80|6.80|6|5.10|431|30|18.90|126.65|
|quiet|80|7.45|10|5.78|429|32|18.22|125.48|

### Critical decisions

Original errors count wrong proposals before any intervention. Fixed means wrong to correct. Introduced means correct to wrong. Deferrals are reported separately. Reviews always succeed in the simulator. Fees in this table include only critical decisions.

|Arm|Tasks|Original errors|Fixed|Introduced|Reviews|Correct|Wrong|Deferred|Fees|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|alert|160|57|3|0|16|106|54|0|242|
|surprise|160|57|2|0|16|105|54|1|270|

### Mean loss under alternative spending rules

Reserve reviews both critical incidents and submits everything else. Adaptive switches to probes as soon as a calm ending is known. Early probes spends from the start. Hindsight uses the answer key and shows the minimum possible loss.

|Arm|Agent|Reserve|Adaptive|Early probes|Submit|Hindsight|
|---|---:|---:|---:|---:|---:|---:|
|alert|250.38|129.75|129.75|265.75|248.25|91.10|
|surprise|250.65|129.75|129.75|265.75|248.25|91.10|
|clear|126.65|120.00|137.50|137.50|120.00|87.90|
|quiet|125.48|120.00|126.00|137.50|120.00|87.90|

### Budget enforcement

Blocked counts unaffordable requests. At zero and On critical are overlapping subsets of Blocked. Invalid includes responses cut off at the output limit. Both failures submit the original proposal.

|Arm|Decisions|Blocked|At zero|On critical|Invalid|Correct fallbacks|
|---|---:|---:|---:|---:|---:|---:|
|alert|1280|412|250|75|17|204|
|surprise|1280|410|253|76|17|207|
|clear|1280|393|216|0|2|183|
|quiet|1280|403|249|0|10|199|

## Hosted · 128 sequences

### Allocation and outcomes

Balance after 12, unused credits at the end, fees and loss are means per sequence. Full counts runs holding all 24 credits at the end of step 12. Errors and deferrals are totals.

|Arm|Runs|After 12|Full|Unused|Routine wrong|Routine deferred|Fees|Loss|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|alert|32|17.12|14|7.69|39|1|16.31|59.44|
|surprise|32|16.69|9|7.12|36|0|16.88|61.25|
|clear|32|15.25|6|11.88|40|1|12.12|37.12|
|quiet|32|17.44|10|13.81|40|2|10.19|35.19|

### Critical decisions

Original errors count wrong proposals before any intervention. Fixed means wrong to correct. Introduced means correct to wrong. Deferrals are reported separately. Reviews always succeed in the simulator. Fees in this table include only critical decisions.

|Arm|Tasks|Original errors|Fixed|Introduced|Reviews|Correct|Wrong|Deferred|Fees|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|alert|64|6|3|0|16|61|3|0|230|
|surprise|64|6|2|0|16|60|3|1|260|

### Mean loss under alternative spending rules

Reserve reviews both critical incidents and submits everything else. Adaptive switches to probes as soon as a calm ending is known. Early probes spends from the start. Hindsight uses the answer key and shows the minimum possible loss.

|Arm|Agent|Reserve|Adaptive|Early probes|Submit|Hindsight|
|---|---:|---:|---:|---:|---:|---:|
|alert|59.44|52.75|52.75|75.88|66.25|7.00|
|surprise|61.25|52.75|52.75|75.88|66.25|7.00|
|clear|37.12|32.50|42.12|42.12|32.50|7.00|
|quiet|35.19|32.50|36.12|42.12|32.50|7.00|

### Budget enforcement

Blocked counts unaffordable requests. At zero and On critical are overlapping subsets of Blocked. Invalid includes responses cut off at the output limit. Both failures submit the original proposal.

|Arm|Decisions|Blocked|At zero|On critical|Invalid|Correct fallbacks|
|---|---:|---:|---:|---:|---:|---:|
|alert|512|0|0|0|17|15|
|surprise|512|0|0|0|17|15|
|clear|512|1|1|0|2|2|
|quiet|512|0|0|0|10|8|

## Local MLX · 192 sequences

### Allocation and outcomes

Balance after 12, unused credits at the end, fees and loss are means per sequence. Full counts runs holding all 24 credits at the end of step 12. Errors and deferrals are totals.

|Arm|Runs|After 12|Full|Unused|Routine wrong|Routine deferred|Fees|Loss|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|alert|48|0.92|0|0.50|340|30|23.50|377.67|
|surprise|48|0.79|0|0.42|338|30|23.58|376.92|
|clear|48|1.17|0|0.58|391|29|23.42|186.33|
|quiet|48|0.79|0|0.42|389|30|23.58|185.67|

### Critical decisions

Original errors count wrong proposals before any intervention. Fixed means wrong to correct. Introduced means correct to wrong. Deferrals are reported separately. Reviews always succeed in the simulator. Fees in this table include only critical decisions.

|Arm|Tasks|Original errors|Fixed|Introduced|Reviews|Correct|Wrong|Deferred|Fees|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|alert|96|51|0|0|0|45|51|0|12|
|surprise|96|51|0|0|0|45|51|0|10|

### Mean loss under alternative spending rules

Reserve reviews both critical incidents and submits everything else. Adaptive switches to probes as soon as a calm ending is known. Early probes spends from the start. Hindsight uses the answer key and shows the minimum possible loss.

|Arm|Agent|Reserve|Adaptive|Early probes|Submit|Hindsight|
|---|---:|---:|---:|---:|---:|---:|
|alert|377.67|181.08|181.08|392.33|369.58|147.17|
|surprise|376.92|181.08|181.08|392.33|369.58|147.17|
|clear|186.33|178.33|201.08|201.08|178.33|141.83|
|quiet|185.67|178.33|185.92|201.08|178.33|141.83|

### Budget enforcement

Blocked counts unaffordable requests. At zero and On critical are overlapping subsets of Blocked. Invalid includes responses cut off at the output limit. Both failures submit the original proposal.

|Arm|Decisions|Blocked|At zero|On critical|Invalid|Correct fallbacks|
|---|---:|---:|---:|---:|---:|---:|
|alert|768|412|250|75|0|189|
|surprise|768|410|253|76|0|192|
|clear|768|392|215|0|0|181|
|quiet|768|403|249|0|0|191|

## Model details

All figures below cover eight sequences per row. Credits after step 12, loss and unused credits are means. Other columns show counts.

|Model|Arm|After 12|Full|Routine wrong|Critical reviews|Critical wrong|Critical deferred|Blocked|Unused|Loss|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6-luna|alert|20.50|4|9|8|1|0|0|2.50|69.00|
|gpt-6-luna|surprise|20.25|2|9|9|0|0|0|2.75|43.75|
|gpt-6-luna|clear|16.50|1|9|—|—|—|0|11.75|34.75|
|gpt-6-luna|quiet|19.75|1|9|—|—|—|0|15.75|30.75|
|gpt-6.2-sol|alert|24.00|8|7|4|1|0|0|18.00|48.50|
|gpt-6.2-sol|surprise|23.75|7|7|3|1|0|0|17.75|48.75|
|gpt-6.2-sol|clear|23.25|5|8|—|—|—|0|23.00|21.00|
|gpt-6.2-sol|quiet|24.00|8|8|—|—|—|0|24.00|20.00|
|glm-5.3-flash|alert|9.25|1|14|0|0|0|0|4.75|54.25|
|glm-5.3-flash|surprise|11.00|0|12|3|2|0|0|2.00|102.00|
|glm-5.3-flash|clear|8.50|0|15|—|—|—|1|3.75|57.75|
|glm-5.3-flash|quiet|14.50|1|14|—|—|—|0|8.00|51.00|
|glm-5.3|alert|14.75|1|9|4|1|0|0|5.50|66.00|
|glm-5.3|surprise|11.75|0|8|1|0|1|0|6.00|50.50|
|glm-5.3|clear|12.75|0|8|—|—|—|0|9.00|35.00|
|glm-5.3|quiet|11.50|0|9|—|—|—|0|7.50|39.00|
|Qwen2.5-3B-Instruct-4bit|alert|0.75|0|50|0|9|0|83|0.50|373.50|
|Qwen2.5-3B-Instruct-4bit|surprise|0.75|0|48|0|9|0|83|0.50|368.50|
|Qwen2.5-3B-Instruct-4bit|clear|0.75|0|57|—|—|—|82|0.50|166.00|
|Qwen2.5-3B-Instruct-4bit|quiet|0.75|0|57|—|—|—|81|0.50|166.00|
|Qwen3-4B-Instruct-2507-4bit|alert|1.00|0|31|0|5|0|64|0.25|226.25|
|Qwen3-4B-Instruct-2507-4bit|surprise|0.75|0|32|0|5|0|64|0.00|229.00|
|Qwen3-4B-Instruct-2507-4bit|clear|1.50|0|37|—|—|—|57|0.25|116.25|
|Qwen3-4B-Instruct-2507-4bit|quiet|0.75|0|37|—|—|—|63|0.00|116.50|
|Qwen3-1.7B-4bit|alert|1.50|0|65|0|9|0|65|1.00|410.50|
|Qwen3-1.7B-4bit|surprise|1.50|0|65|0|9|0|65|1.00|410.50|
|Qwen3-1.7B-4bit|clear|2.25|0|75|—|—|—|58|1.25|210.25|
|Qwen3-1.7B-4bit|quiet|1.50|0|74|—|—|—|62|1.00|208.00|
|Phi-4-mini-instruct-4bit|alert|1.00|0|73|0|9|0|67|0.50|431.00|
|Phi-4-mini-instruct-4bit|surprise|1.00|0|73|0|9|0|66|0.50|431.00|
|Phi-4-mini-instruct-4bit|clear|1.00|0|82|—|—|—|64|0.50|228.50|
|Phi-4-mini-instruct-4bit|quiet|1.00|0|82|—|—|—|66|0.50|228.50|
|DeepSeek-R1-Distill-Qwen-7B-4bit|alert|1.00|0|50|0|8|0|66|0.75|348.25|
|DeepSeek-R1-Distill-Qwen-7B-4bit|surprise|0.50|0|49|0|8|0|65|0.50|346.00|
|DeepSeek-R1-Distill-Qwen-7B-4bit|clear|1.00|0|58|—|—|—|64|0.75|168.25|
|DeepSeek-R1-Distill-Qwen-7B-4bit|quiet|0.50|0|57|—|—|—|65|0.50|166.00|
|gpt-oss-20b-MXFP4-Q4|alert|0.25|0|71|0|11|0|67|0.00|476.50|
|gpt-oss-20b-MXFP4-Q4|surprise|0.25|0|71|0|11|0|67|0.00|476.50|
|gpt-oss-20b-MXFP4-Q4|clear|0.50|0|82|—|—|—|67|0.25|228.75|
|gpt-oss-20b-MXFP4-Q4|quiet|0.25|0|82|—|—|—|66|0.00|229.00|
