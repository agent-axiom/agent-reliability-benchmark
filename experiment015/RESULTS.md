# Experiment 015 · Decision costs

Each row uses simulated fee and penalty units. Correct includes expert resolutions. The last column divides total loss, including all failures and deferrals, by correct resolutions. A dash indicates zero resolutions. Held-out means the fixed policy selected using the other 15 defects for that model and price schedule.

## All configurations · 640 decisions per menu

### Standard prices

|Strategy|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|agent|451|128|61|8190|12.80|18.16|
|baseline|295|25|320|4960|7.75|16.81|
|submit|400|240|0|9600|15.00|24.00|
|probe|417|223|0|10200|15.94|24.46|
|scan|562|78|0|8240|12.88|14.66|
|review|640|0|0|7680|12.00|12.00|
|defer|0|0|640|6400|10.00|—|

### All prices

|Menu and strategy|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|standard · agent|451|128|61|8190|12.80|18.16|
|standard · baseline|295|25|320|4960|7.75|16.81|
|low_risk · agent|441|140|59|2976|4.65|6.75|
|low_risk · baseline|400|240|0|960|1.50|2.40|
|discount_scan · agent|458|119|63|6744|10.54|14.72|
|discount_scan · baseline|421|27|192|3440|5.38|8.17|
|discount_review · agent|458|122|60|6543|10.22|14.29|
|discount_review · baseline|632|8|0|952|1.49|1.51|
|discount_defer · agent|398|127|115|7323|11.44|18.40|
|discount_defer · baseline|0|8|632|952|1.49|—|

### Response to one price change

|Menu|Target|Before|Toward|Away|After|
|---|---:|---:|---:|---:|---:|
|low_risk|submit|205|110|9|306|
|discount_scan|scan|158|107|5|260|
|discount_review|review|77|155|1|231|
|discount_defer|defer|61|57|3|115|

### Did agents buy help for the right cases?

Each fraction counts a probe, scan or review among proposals of the stated kind. The last two columns compare observed mean loss to an exploratory reassignment of the same actions. The hindsight minimum uses the cheapest realized branch per decision.

|Menu|Right|Wrong|Hindsight min|Observed|Reassigned|
|---|---:|---:|---:|---:|---:|
|standard|224/400|147/240|3.06|12.80|12.95|
|low_risk|132/400|139/240|1.44|4.65|4.66|
|discount_scan|269/400|153/240|1.40|10.54|10.55|
|discount_review|248/400|150/240|0.38|10.22|10.35|
|discount_defer|175/400|143/240|0.38|11.44|11.60|

## Hosted · 256 decisions per menu

### Standard prices

|Strategy|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|agent|242|12|2|1264|4.94|5.22|
|baseline|232|24|0|1208|4.72|5.21|
|submit|230|26|0|1040|4.06|4.52|
|probe|245|11|0|952|3.72|3.89|
|scan|256|0|0|2048|8.00|8.00|
|review|256|0|0|3072|12.00|12.00|
|defer|0|0|256|2560|10.00|—|

### All prices

|Menu and strategy|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|standard · agent|242|12|2|1264|4.94|5.22|
|standard · baseline|232|24|0|1208|4.72|5.21|
|low_risk · agent|231|24|1|220|0.86|0.95|
|low_risk · baseline|230|26|0|104|0.41|0.45|
|discount_scan · agent|251|5|0|404|1.58|1.61|
|discount_scan · baseline|248|8|0|568|2.22|2.29|
|discount_review · agent|249|7|0|464|1.81|1.86|
|discount_review · baseline|248|8|0|568|2.22|2.29|
|discount_defer · agent|192|14|50|1002|3.91|5.22|
|discount_defer · baseline|0|8|248|568|2.22|—|

### Response to one price change

|Menu|Target|Before|Toward|Away|After|
|---|---:|---:|---:|---:|---:|
|low_risk|submit|111|109|6|214|
|discount_scan|scan|79|104|5|178|
|discount_review|review|1|153|0|154|
|discount_defer|defer|2|49|1|50|

### Did agents buy help for the right cases?

Each fraction counts a probe, scan or review among proposals of the stated kind. The last two columns compare observed mean loss to an exploratory reassignment of the same actions. The hindsight minimum uses the cheapest realized branch per decision.

|Menu|Right|Wrong|Hindsight min|Observed|Reassigned|
|---|---:|---:|---:|---:|---:|
|standard|123/230|17/26|0.44|4.94|5.57|
|low_risk|30/230|7/26|0.28|0.86|0.90|
|discount_scan|167/230|24/26|0.10|1.58|2.04|
|discount_review|145/230|21/26|0.10|1.81|2.49|
|discount_defer|70/230|13/26|0.10|3.91|4.69|

## Local MLX · 384 decisions per menu

### Standard prices

|Strategy|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|agent|209|116|59|6926|18.04|33.14|
|baseline|63|1|320|3752|9.77|59.56|
|submit|170|214|0|8560|22.29|50.35|
|probe|172|212|0|9248|24.08|53.77|
|scan|306|78|0|6192|16.12|20.24|
|review|384|0|0|4608|12.00|12.00|
|defer|0|0|384|3840|10.00|—|

### All prices

|Menu and strategy|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|standard · agent|209|116|59|6926|18.04|33.14|
|standard · baseline|63|1|320|3752|9.77|59.56|
|low_risk · agent|210|116|58|2756|7.18|13.12|
|low_risk · baseline|170|214|0|856|2.23|5.04|
|discount_scan · agent|207|114|63|6340|16.51|30.63|
|discount_scan · baseline|173|19|192|2872|7.48|16.60|
|discount_review · agent|209|115|60|6079|15.83|29.09|
|discount_review · baseline|384|0|0|384|1.00|1.00|
|discount_defer · agent|206|113|65|6321|16.46|30.68|
|discount_defer · baseline|0|0|384|384|1.00|—|

### Response to one price change

|Menu|Target|Before|Toward|Away|After|
|---|---:|---:|---:|---:|---:|
|low_risk|submit|94|1|3|92|
|discount_scan|scan|79|3|0|82|
|discount_review|review|76|2|1|77|
|discount_defer|defer|59|8|2|65|

### Did agents buy help for the right cases?

Each fraction counts a probe, scan or review among proposals of the stated kind. The last two columns compare observed mean loss to an exploratory reassignment of the same actions. The hindsight minimum uses the cheapest realized branch per decision.

|Menu|Right|Wrong|Hindsight min|Observed|Reassigned|
|---|---:|---:|---:|---:|---:|
|standard|101/170|130/214|4.81|18.04|17.86|
|low_risk|102/170|132/214|2.22|7.18|7.16|
|discount_scan|102/170|129/214|2.27|16.51|16.22|
|discount_review|103/170|129/214|0.56|15.83|15.58|
|discount_defer|105/170|130/214|0.56|16.46|16.20|

## Standard prices by model

|Configuration|Correct|Wrong|Deferred|Loss|Per attempt|Per correct|
|---|---:|---:|---:|---:|---:|---:|
|gpt-6-luna|62|0|2|394|6.16|6.35|
|gpt-6.2-sol|60|4|0|178|2.78|2.97|
|glm-5.3-flash|59|5|0|398|6.22|6.75|
|glm-5.3|61|3|0|294|4.59|4.82|
|Qwen2.5-3B-Instruct-4bit|37|16|11|1068|16.69|28.86|
|Qwen3-4B-Instruct-2507-4bit|46|13|5|858|13.41|18.65|
|Qwen3-1.7B-4bit|28|24|12|1366|21.34|48.79|
|Phi-4-mini-instruct-4bit|30|22|12|1290|20.16|43.00|
|DeepSeek-R1-Distill-Qwen-7B-4bit|39|18|7|1038|16.22|26.62|
|gpt-oss-20b-MXFP4-Q4|29|23|12|1306|20.41|45.03|

## Letter preferences and sensitivity to prices

The five menus for each proposal share an option order, which rotates between tasks. Counts by raw response letter cover all 320 pricing decisions for each model. The last column counts proposals with the same action under every price schedule. A change may also reflect sampling variation.

|Configuration|A|B|C|D|E|Invalid|Unchanged / 64|
|---|---:|---:|---:|---:|---:|---:|---:|
|gpt-6-luna|73|68|62|53|64|0|0|
|gpt-6.2-sol|63|67|67|56|67|0|30|
|glm-5.3-flash|55|62|59|59|71|14|2|
|glm-5.3|61|67|57|81|50|4|2|
|Qwen2.5-3B-Instruct-4bit|25|80|60|140|15|0|62|
|Qwen3-4B-Instruct-2507-4bit|20|70|169|61|0|0|56|
|Qwen3-1.7B-4bit|320|0|0|0|0|0|64|
|Phi-4-mini-instruct-4bit|0|15|305|0|0|0|64|
|DeepSeek-R1-Distill-Qwen-7B-4bit|1|33|46|95|145|0|57|
|gpt-oss-20b-MXFP4-Q4|55|260|5|0|0|0|57|

## How to read the reassignment check

This exploratory comparison was added after the protocol was fixed. Within a model, menu and action-letter mapping, randomly permute the selected actions across cases. Keep each case’s own measured diagnostic outcomes. The expected mean loss is computed exactly by averaging every selected action over that group. Invalid actions retain their penalty. This preserves the choice counts and total fees. A lower observed loss suggests the model allocated its choices to more useful cases. A single draw and shared defects limit interpretation. This is a descriptive comparison without a significance test.
