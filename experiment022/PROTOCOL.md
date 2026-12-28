# 022 · How Many Tests Are Enough?

Frozen before inference. Measure how often a short benchmark picks a model that comes close to the best available stack on other defects. This is a finite-panel experiment on **regression test attribution**. A test here means one defect question, irrespective of how often we ask it.

## Evidence

128 manually selected fixes, 32 each from OpenAI Agents Python, Pydantic AI, LangGraph and Agno. One distinct upstream PR per defect. Require a production Python change and a new named test with a check in the fix, absent by name from the previous version of that file. Exclude prior 005/008 SDK PRs and test identifiers. Inspect upstream subjects and test names, paraphrase symptoms in English, group related defects by hand. Evidence concerns patch membership. No historical pytest executions, reproduction claims, or guarantees about prior exposure in pretraining.

Each quartet supplies all four options for each of its four questions. The target appears once per position across the block. The model sees only project, symptom and bare function names. No history, feedback, PR number or code. Every model sees both the frozen original order and a left shift by one. Score one uppercase letter after stripping whitespace. Other outputs and hosted length stops are wrong. No retry on content. The same six local MLX stacks choose the highest scoring single letter under a token mask. The four hosted stacks use low reasoning, free text and a 384-token ceiling. Comparisons include decoding and serving. Use one shared $5 reservation ledger for hosted attempts.

## Primary endpoint

* For each of 4,096 paired splits, order eight blocks per framework by ascending SHA-256 of the UTF-8 string 022:split:block (decimal split 0–4095, global block 1–32). Hold out the last two per framework, giving 32 defects. No candidate name crosses the partition.
* Interleave the remaining six blocks per framework by depth. At each depth order the four cases in each block by the same hash rule using case ID in place of block. Interleave by case position then framework in bank order. Use nested prefixes of 4, 8, 16, 32, 48, 64, 80, 96. All ten stacks see identical balanced prefixes. Select the highest original accuracy. Give tied leaders equal weight without looking at held-out answers.
* Evaluate on the **original** held-out menus. Compute the chance of trailing the best of ten there by at most five percentage points (at most one question out of 32). Report the first sampled size reaching 90% and staying there through every larger sampled size. If no size qualifies, say so. Also report exact best including ties, mean regret in percentage points and frequency of tied selection. An oracle picked on the holdout is optimistic.
* Repeat with rotated evaluation only, then with both selection and evaluation rotated. Separately, train the selector on the other three frameworks (96 questions) and evaluate the omitted framework (32). Compare with a uniform pick and a simple lexical check counting distinct lowercase alphanumeric tokens shared by symptom and name with fractional ties. Neither baseline enters the ten-way race.

The splits reuse observations. They quantify variation in the composition of this bank, with one completion per order. They cannot establish independent replication, a universal minimum, production success or safe deployment. No early stopping based on quality.
