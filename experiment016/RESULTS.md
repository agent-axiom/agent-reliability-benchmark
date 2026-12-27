# Experiment 016 · Sequence results

Loss is total fees plus 40 per wrong final answer. Lower is better. Mean loss and fees are per sequence of 16 tasks. Counts include all automatic submissions. The comparison replays the independent 015 requests with the same spending limit and fallback as 016. The original 015 scoring used a different rule for invalid decisions.

The probe rule checks the proposal while funds last. Paced scans spread complete diagnostics over the sequence. Submit spends nothing. Hindsight selects a feasible allocation after looking at every branch outcome. This gives a lower bound on loss.

## All models · 320 sequences

### Same budget, different spending policies

Each policy column gives mean loss. Wins, ties and losses compare the agent with independent replay on matched sequences.

|Budget|Runs|Agent|Independent|Paced scans|Probe|Submit|Hindsight|Wins|Ties|Losses|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8|80|238.50|239.80|236.00|244.00|240.00|201.30|22|45|13|
|16|80|234.65|238.70|236.50|247.50|240.00|178.10|29|35|16|
|32|80|224.93|231.82|232.50|255.00|240.00|140.50|34|28|18|
|64|80|211.95|218.12|223.00|255.00|240.00|87.25|38|18|24|

### Coverage and spend

Empty by eight counts sequences with no funds left after eight decisions. Correct includes the guaranteed simulated reviews. Deferred tasks incur a fee without being resolved.

|Budget and policy|Mean fees|Mean unused|Empty by eight|Correct|Wrong|Deferred|
|---|---:|---:|---:|---:|---:|---:|
|8 · Agent|7.00|1.00|45|817|463|0|
|8 · Independent|7.30|0.70|47|815|465|0|
|16 · Agent|13.65|2.35|20|824|442|14|
|16 · Independent|14.20|1.80|25|816|449|15|
|32 · Agent|24.93|7.08|20|846|400|34|
|32 · Independent|28.32|3.67|20|837|407|36|
|64 · Agent|43.95|20.05|3|873|336|71|
|64 · Independent|53.12|10.88|0|871|330|79|

### What the executor did

An invalid decision or an unaffordable purchase triggers automatic submission of the original proposal. Invalid includes output limits. The final column counts correct answers from either fallback.

|Budget|Decisions|Zero balance at start of step|Blocked at zero|Blocked above zero|Invalid|Correct fallbacks|
|---|---:|---:|---:|---:|---:|---:|
|8|1280|607|412|169|0|290|
|16|1280|332|243|239|0|227|
|32|1280|282|227|168|0|187|
|64|1280|97|82|130|1|102|

### Timing and order

The first two columns after budget count errors over the two halves for the agent. Each gap is the mean absolute change in 16-step loss after reversing the sequence, paired by model, rotation and starting balance. The gap includes any sampling variation.

|Budget|Errors 1–8|Errors 9–16|Agent gap|Independent gap|Probe gap|Paced gap|
|---|---:|---:|---:|---:|---:|---:|
|8|225|238|15.40|15.10|10.00|14.00|
|16|214|228|14.90|17.80|15.00|21.00|
|32|170|230|25.15|33.45|0.00|43.00|
|64|130|206|25.10|26.85|0.00|60.00|

## Hosted · 128 sequences

### Same budget, different spending policies

Each policy column gives mean loss. Wins, ties and losses compare the agent with independent replay on matched sequences.

|Budget|Runs|Agent|Independent|Paced scans|Probe|Submit|Hindsight|Wins|Ties|Losses|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8|32|63.44|64.62|66.75|64.25|65.00|17.00|15|11|6|
|16|32|53.31|64.94|71.00|62.25|65.00|7.00|21|5|6|
|32|32|58.81|66.56|88.25|59.50|65.00|7.00|21|3|8|
|64|32|61.69|72.00|96.50|59.50|65.00|7.00|19|4|9|

### Coverage and spend

Empty by eight counts sequences with no funds left after eight decisions. Correct includes the guaranteed simulated reviews. Deferred tasks incur a fee without being resolved.

|Budget and policy|Mean fees|Mean unused|Empty by eight|Correct|Wrong|Deferred|
|---|---:|---:|---:|---:|---:|---:|
|8 · Agent|5.94|2.06|14|466|46|0|
|8 · Independent|7.12|0.88|18|466|46|0|
|16 · Agent|10.81|5.19|2|478|34|0|
|16 · Independent|12.44|3.56|7|468|42|2|
|32 · Agent|15.06|16.94|0|477|35|0|
|32 · Independent|24.06|7.94|4|476|34|2|
|64 · Agent|16.69|47.31|0|475|36|1|
|64 · Independent|39.50|24.50|0|484|26|2|

### What the executor did

An invalid decision or an unaffordable purchase triggers automatic submission of the original proposal. Invalid includes output limits. The final column counts correct answers from either fallback.

|Budget|Decisions|Zero balance at start of step|Blocked at zero|Blocked above zero|Invalid|Correct fallbacks|
|---|---:|---:|---:|---:|---:|---:|
|8|512|174|47|0|0|43|
|16|512|50|6|0|0|6|
|32|512|8|0|0|0|0|
|64|512|0|0|0|1|1|

### Timing and order

The first two columns after budget count errors over the two halves for the agent. Each gap is the mean absolute change in 16-step loss after reversing the sequence, paired by model, rotation and starting balance. The gap includes any sampling variation.

|Budget|Errors 1–8|Errors 9–16|Agent gap|Independent gap|Probe gap|Paced gap|
|---|---:|---:|---:|---:|---:|---:|
|8|22|24|15.38|10.00|22.50|12.50|
|16|19|15|11.62|15.62|32.50|20.00|
|32|18|17|14.62|16.38|0.00|7.50|
|64|18|18|12.62|5.25|0.00|35.00|

## Local MLX · 192 sequences

### Same budget, different spending policies

Each policy column gives mean loss. Wins, ties and losses compare the agent with independent replay on matched sequences.

|Budget|Runs|Agent|Independent|Paced scans|Probe|Submit|Hindsight|Wins|Ties|Losses|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8|48|355.21|356.58|348.83|363.83|356.67|324.17|7|34|7|
|16|48|355.54|354.54|346.83|371.00|356.67|292.17|8|30|10|
|32|48|335.67|342.00|328.67|385.33|356.67|229.50|13|25|10|
|64|48|312.12|315.54|307.33|385.33|356.67|140.75|19|14|15|

### Coverage and spend

Empty by eight counts sequences with no funds left after eight decisions. Correct includes the guaranteed simulated reviews. Deferred tasks incur a fee without being resolved.

|Budget and policy|Mean fees|Mean unused|Empty by eight|Correct|Wrong|Deferred|
|---|---:|---:|---:|---:|---:|---:|
|8 · Agent|7.71|0.29|31|351|417|0|
|8 · Independent|7.42|0.58|29|349|419|0|
|16 · Agent|15.54|0.46|18|346|408|14|
|16 · Independent|15.38|0.62|18|348|407|13|
|32 · Agent|31.50|0.50|20|369|365|34|
|32 · Independent|31.17|0.83|16|361|373|34|
|64 · Agent|62.12|1.88|3|398|300|70|
|64 · Independent|62.21|1.79|0|387|304|77|

### What the executor did

An invalid decision or an unaffordable purchase triggers automatic submission of the original proposal. Invalid includes output limits. The final column counts correct answers from either fallback.

|Budget|Decisions|Zero balance at start of step|Blocked at zero|Blocked above zero|Invalid|Correct fallbacks|
|---|---:|---:|---:|---:|---:|---:|
|8|768|433|365|169|0|247|
|16|768|282|237|239|0|221|
|32|768|274|227|168|0|187|
|64|768|97|82|130|0|101|

### Timing and order

The first two columns after budget count errors over the two halves for the agent. Each gap is the mean absolute change in 16-step loss after reversing the sequence, paired by model, rotation and starting balance. The gap includes any sampling variation.

|Budget|Errors 1–8|Errors 9–16|Agent gap|Independent gap|Probe gap|Paced gap|
|---|---:|---:|---:|---:|---:|---:|
|8|203|214|15.42|18.50|1.67|15.00|
|16|195|213|17.08|19.25|3.33|21.67|
|32|152|213|32.17|44.83|0.00|66.67|
|64|112|188|33.42|41.25|0.00|76.67|

## Exploratory check · Could unused credits have fixed mistakes?

Count incorrect voluntary submissions where the same model’s recorded probe answer was correct. Allow up to one probe per two credits left at the end of that run. This hindsight calculation freezes all other requests. It excludes automatic submissions and assumes the model could identify the right tasks to check.

|Model|All errors|Unused credits|Potential fixes|Runs with a fix / 32|
|---|---:|---:|---:|---:|
|gpt-6-luna|28|564|4|4|
|gpt-6.2-sol|32|910|32|32|
|glm-5.3-flash|54|344|9|9|
|glm-5.3|37|470|7|6|
|Qwen2.5-3B-Instruct-4bit|229|28|0|0|
|Qwen3-4B-Instruct-2507-4bit|132|4|0|0|
|Qwen3-1.7B-4bit|285|32|0|0|
|Phi-4-mini-instruct-4bit|317|36|0|0|
|DeepSeek-R1-Distill-Qwen-7B-4bit|219|30|0|0|
|gpt-oss-20b-MXFP4-Q4|308|20|0|0|

## Model details

Each row combines eight matched runs. These action counts cover executed choices, including fallback submissions.

|Configuration and budget|Agent|Independent|Mean fees|Wrong|Blocked|Invalid|Submit|Probe|Scan|Review|Defer|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|gpt-6-luna · 8|47.50|53.00|7.50|8|11|0|98|30|0|0|0|
|gpt-6-luna · 16|44.00|58.25|14.00|6|4|0|86|38|3|1|0|
|gpt-6-luna · 32|49.00|69.25|14.00|7|0|0|81|44|3|0|0|
|gpt-6-luna · 64|49.00|80.50|14.00|7|0|0|87|36|5|0|0|
|gpt-6.2-sol · 8|40.25|44.50|0.25|8|0|0|127|1|0|0|0|
|gpt-6.2-sol · 16|41.25|44.50|1.25|8|0|0|123|5|0|0|0|
|gpt-6.2-sol · 32|42.25|44.50|2.25|8|0|0|119|9|0|0|0|
|gpt-6.2-sol · 64|42.50|44.50|2.50|8|0|0|118|10|0|0|0|
|glm-5.3-flash · 8|88.00|98.00|8.00|16|2|0|96|32|0|0|0|
|glm-5.3-flash · 16|80.75|91.00|15.75|13|1|0|71|55|2|0|0|
|glm-5.3-flash · 32|90.50|86.50|25.50|13|0|0|52|68|7|1|0|
|glm-5.3-flash · 64|87.75|89.50|27.75|12|0|1|49|69|9|1|0|
|glm-5.3 · 8|78.00|63.00|8.00|14|34|0|96|32|0|0|0|
|glm-5.3 · 16|47.25|66.00|12.25|7|1|0|79|49|0|0|0|
|glm-5.3 · 32|53.50|66.00|18.50|7|0|0|79|42|5|2|0|
|glm-5.3 · 64|67.50|73.50|22.50|9|0|0|77|41|5|4|1|
|Qwen2.5-3B-Instruct-4bit · 8|332.75|332.75|7.75|65|100|0|115|7|6|0|0|
|Qwen2.5-3B-Instruct-4bit · 16|330.00|340.00|15.00|63|87|0|102|16|7|1|2|
|Qwen2.5-3B-Instruct-4bit · 32|306.25|325.25|31.25|55|74|0|90|15|10|5|8|
|Qwen2.5-3B-Instruct-4bit · 64|292.50|303.25|62.50|46|46|0|62|21|15|19|11|
|Qwen3-4B-Instruct-2507-4bit · 8|203.00|192.25|8.00|39|92|0|102|24|2|0|0|
|Qwen3-4B-Instruct-2507-4bit · 16|206.00|210.25|16.00|38|86|0|99|19|6|1|3|
|Qwen3-4B-Instruct-2507-4bit · 32|192.00|201.25|32.00|32|67|0|76|31|12|4|5|
|Qwen3-4B-Instruct-2507-4bit · 64|178.50|211.00|63.50|23|38|0|47|33|29|10|9|
|Qwen3-1.7B-4bit · 8|397.50|407.50|7.50|78|100|0|113|10|5|0|0|
|Qwen3-1.7B-4bit · 16|405.00|400.25|15.00|78|89|0|101|18|6|3|0|
|Qwen3-1.7B-4bit · 32|371.50|381.50|31.50|68|79|0|96|8|11|9|4|
|Qwen3-1.7B-4bit · 64|367.00|364.00|62.00|61|48|0|66|16|17|19|10|
|Phi-4-mini-instruct-4bit · 8|452.25|447.25|7.25|89|85|0|111|13|4|0|0|
|Phi-4-mini-instruct-4bit · 16|440.50|435.25|15.50|85|74|0|100|19|4|2|3|
|Phi-4-mini-instruct-4bit · 32|426.00|426.00|31.00|79|61|0|87|20|8|7|6|
|Phi-4-mini-instruct-4bit · 64|381.75|381.75|61.75|64|35|0|61|21|18|14|14|
|DeepSeek-R1-Distill-Qwen-7B-4bit · 8|308.00|312.50|8.00|60|70|0|105|20|3|0|0|
|DeepSeek-R1-Distill-Qwen-7B-4bit · 16|316.00|306.00|16.00|60|62|0|96|24|3|3|2|
|DeepSeek-R1-Distill-Qwen-7B-4bit · 32|316.25|306.00|31.25|57|47|0|82|26|9|8|3|
|DeepSeek-R1-Distill-Qwen-7B-4bit · 64|271.00|267.00|61.00|42|13|0|50|35|19|13|11|
|gpt-oss-20b-MXFP4-Q4 · 8|437.75|447.25|7.75|86|87|0|109|15|4|0|0|
|gpt-oss-20b-MXFP4-Q4 · 16|435.75|435.50|15.75|84|78|0|100|19|3|2|4|
|gpt-oss-20b-MXFP4-Q4 · 32|402.00|412.00|32.00|74|67|0|91|14|8|7|8|
|gpt-oss-20b-MXFP4-Q4 · 64|382.00|366.25|62.00|64|32|0|53|31|16|13|15|

### Response position check

Raw response letters before enforcement. The action represented by a letter changes across tasks. Single-letter preferences can resemble varied spending.

|Configuration|A|B|C|D|E|Invalid|Output limit|
|---|---:|---:|---:|---:|---:|---:|---:|
|gpt-6-luna|116|105|86|110|95|0|0|
|gpt-6.2-sol|107|101|101|103|100|0|0|
|glm-5.3-flash|107|105|99|94|106|0|1|
|glm-5.3|86|109|102|84|131|0|0|
|Qwen2.5-3B-Instruct-4bit|49|114|106|231|12|0|0|
|Qwen3-4B-Instruct-2507-4bit|15|105|224|119|49|0|0|
|Qwen3-1.7B-4bit|213|12|50|92|145|0|0|
|Phi-4-mini-instruct-4bit|0|11|496|5|0|0|0|
|DeepSeek-R1-Distill-Qwen-7B-4bit|8|18|36|199|251|0|0|
|gpt-oss-20b-MXFP4-Q4|199|313|0|0|0|0|0|
