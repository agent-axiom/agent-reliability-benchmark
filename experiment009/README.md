# 009 · When Should an Agent Ignore Its Memory?

Fresh calls for ten models on the same [16 real defects](../docs/lab/transfer/experiment008-cases.jsonl) and four cyclic answer orders as 008. Each model selects a test by name. The nearest source is chosen by 008 word-set Jaccard overlap among 24 historical tasks in 005. Its record contains the same model's previous choice and verified answer. No current outcome enters a gate.

|Policy|When does it include the source record?|
|---|---|
|No memory|Never|
|Always retrieve|Every time|
|Similarity threshold|Jaccard at least 0.10, fixed before this run|
|Agent-decided|An extra call compares the two symptoms. Definitely or probably retrieve opens the record. Invalid decisions default to ignore.|
|Verified memory|Only if that model chose the correct source test in all four orders in 005|

The agent gate rotates four confidence labels with the answer order. Only the gate sees the previous symptom on an ignore decision. The final call starts fresh and gets the same 008 prompt for its selected route. Gates can vary across rotations. Verified means prior consistency, not additional validation of the target or a guarantee of relevance. No fallback to a different source. All five arms generate fresh answers even when prompts match. Sampling can produce differences under identical routes.

Primary endpoint is robust hits out of 160 model–defect pairs per policy, requiring four correct orders. Secondary measures are individual hits out of 640, memory use, robust gains and losses against no memory, and token cost including gate calls. Invalid test choices miss. Repeated orders are dependent. The cohort was studied previously and the policies are exploratory, not independent validation. Single SDK, one run, different local and hosted interfaces. This probes in-context test selection only.
