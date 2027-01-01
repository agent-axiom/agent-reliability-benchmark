# Agent Reliability Benchmark · Cloud Edition 0.2.1

[Русский](README.ru.md) · [Benchmark website](https://reliability.kosarevsky.dev/) · [@abenchmar on X](https://x.com/abenchmar)

See how AI agents make decisions and use tools across 150 simulated store scenarios.

[![Share on X](.github/share-x.svg)][share-on-x]

[share-on-x]: https://x.com/intent/tweet?text=A%20refund%20goes%20through%2C%20but%20the%20confirmation%20never%20arrives.%20Does%20the%20AI%20agent%20check%20the%20status%20or%20pay%20twice%3F%0A%0AExplore%20tool%20calls%20and%20decisions%20across%20150%20simulated%20store%20scenarios%20in%20the%20Agent%20Reliability%20Benchmark.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2F

## Latest experiment

<!-- experiments -->

**[028 · Is a Benchmark Better Than a Prior?](https://reliability.kosarevsky.dev/lab/prior/)** · [128 new fixes](https://reliability.kosarevsky.dev/lab/prior/experiment028-cases.jsonl) · [3,584 responses](https://reliability.kosarevsky.dev/lab/prior/experiment028.jsonl) · [Results](https://reliability.kosarevsky.dev/lab/prior/experiment028-results.jsonl)

**The historical pick won on this bank.** Keeping GPT-6.2 Sol from 027 gave 92.22% mean held-out accuracy. A weighted 20-question benchmark scored 91.38% across 4,096 overlapping splits of 128 new fixes. It changed the pick 597 times. Nine switches helped, 576 hurt and 12 tied. Among six pairs, the test beat the historical rule only for GPT-6 Luna vs GLM-5.3 Flash.

[![Share on X · 028](.github/share-x.svg)](https://x.com/intent/tweet?text=Is%20a%20benchmark%20better%20than%20a%20prior%3F%0A%0AThe%20historical%20pick%20scored%2092.22%25%20on%20held-out%20questions.%20A%20fresh%2020-question%20weighted%20test%20changed%20the%20pick%20597%20times.%20Only%209%20switches%20helped.%20Explore%20which%20model%20pairs%20benefited.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fprior%2F)

<details>
<summary>Previous experiments and tools</summary>

**[027 · Can We Correct Benchmark Selection Bias?](https://reliability.kosarevsky.dev/lab/bias/)** · [128 fixes](https://reliability.kosarevsky.dev/lab/bias/experiment027-cases.jsonl) · [3,584 new responses](https://reliability.kosarevsky.dev/lab/bias/experiment027.jsonl) · [Results](https://reliability.kosarevsky.dev/lab/bias/experiment027-results.jsonl)

On the same 20 questions, weighting by inverse sampling probability cut the mean absolute error of the GLM-5.3 Flash vs GLM-5.3 gap from 3.645 to 2.921 percentage points. The winner score on 32 separate questions fell from 59.33% to 57.73% with half credit for tied picks. Across six pairs, weighting improved gap estimates on all six and winner scores on two.

[![Share on X · 027](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20we%20correct%20selection%20bias%3F%0A%0AWeighting%20the%20same%2020%20questions%20reduced%20the%20mean%20absolute%20error%20in%20the%20GLM%20accuracy%20gap%20from%203.65%20to%202.92%20points.%20The%20score%20for%20predicting%20the%20winner%20fell%20from%2059.33%25%20to%2057.73%25.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fbias%2F)

**[026 · Can a Benchmark Know When to Abstain?](https://reliability.kosarevsky.dev/lab/abstain/)** · [128 cases](https://reliability.kosarevsky.dev/lab/abstain/experiment026-cases.jsonl) · [3,584 new responses](https://reliability.kosarevsky.dev/lab/abstain/experiment026.jsonl) · [Results](https://reliability.kosarevsky.dev/lab/abstain/experiment026-results.jsonl)

For GLM-5.3 Flash vs GLM-5.3 on 20 hard questions, requiring the pooled winner to win three of four answer orders withheld 383 wrong and 255 right picks. **Coverage fell from 99.38% to 82.21%. Risk among recommendations rose from 69.31% to 71.25%.** Replay any of 4,096 splits and vary the cost of deferral.

[![Share on X · 026](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20a%20benchmark%20know%20when%20to%20abstain%3F%0A%0AFor%20the%20two%20GLM%20models%2C%20requiring%20a%20win%20in%20three%20of%20four%20orders%20blocked%20383%20wrong%20picks.%20The%20error%20rate%20among%20the%20remaining%20recommendations%20rose%20from%2069.31%25%20to%2071.25%25.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fabstain%2F)

**[025 · Can Cheap Models Tell Strong Models Apart?](https://reliability.kosarevsky.dev/lab/duels/)** · [128 fixes](https://reliability.kosarevsky.dev/lab/duels/experiment025-cases.jsonl) · [3,584 fresh calls](https://reliability.kosarevsky.dev/lab/duels/experiment025.jsonl) · [Results](https://reliability.kosarevsky.dev/lab/duels/experiment025-results.jsonl)

We chose GPT-6 Luna and GLM-5.3 Flash before inference because their scores were closest in 024. Selecting 20 questions with the most local errors raised the tie-adjusted score from **67.60% to 72.69%**. Ties fell from 35.73% to 17.35%, while wrong picks rose from 14.54% to 18.64%. Always picking Luna scored 98.97% on decisive holdouts. Replay any of 4,096 splits across all six pairs.

[![Share on X · 025](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20cheap%20models%20tell%20strong%20models%20apart%3F%0A%0AFor%20Luna%20versus%20Flash%2C%2020%20hard%20questions%20cut%20ties%20from%2035.73%25%20to%2017.35%25.%20Wrong%20picks%20also%20rose%2C%20from%2014.54%25%20to%2018.64%25.%20Try%20the%20same%20test%20in%20four%20different%20orders.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fduels%2F)

**[024 · Can Cheap Models Build Benchmarks for Expensive Models?](https://reliability.kosarevsky.dev/lab/curation/)** · [128 new fixes](https://reliability.kosarevsky.dev/lab/curation/experiment024-cases.jsonl) · [3,584 calls](https://reliability.kosarevsky.dev/lab/curation/experiment024.jsonl) · [Results](https://reliability.kosarevsky.dev/lab/curation/experiment024-results.jsonl)

Six local models ranked the tests for four hosted candidates. With 20 tests, selecting the hardest raised the chance of picking a model within four hits of the best on 128 held-out calls from **73.26% to 96.63%**. Removing GPT-6.2 Sol in a follow-up check reduced the gain from 23.36 to **1.78 percentage points**.

[![Share on X · 024](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20cheap%20models%20pick%20the%20tests%3F%0A%0ASix%20local%20models%20ranked%20128%20questions.%20The%2020%20they%20missed%20most%20often%20picked%20a%20near-best%20cloud%20model%2096.63%25%20of%20the%20time%2C%20versus%2073.26%25%20for%20a%20random%20set%20of%2020.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fcuration%2F)

**[023 · Can Harder Tests Make Benchmarks More Reliable?](https://reliability.kosarevsky.dev/lab/difficulty/)** · [128 pilot profiles](https://reliability.kosarevsky.dev/lab/difficulty/experiment023-cases.jsonl) · [2,560 fresh calls](https://reliability.kosarevsky.dev/lab/difficulty/experiment023.jsonl) · [Results](https://reliability.kosarevsky.dev/lab/difficulty/experiment023-results.jsonl)

Using prior errors from 022, we selected 20 hard questions and compared them with 20 random ones across 4,096 overlapping splits. The pick came within one answer of the best on 32 held-out questions 97.73% versus 83.28% of the time. With a second order of choices the rates were 87.47% versus 87.42%. The lab also compares 20 against 100 on a smaller holdout.

[![Share on X · 023](.github/share-x.svg)](https://x.com/intent/tweet?text=Do%20harder%20tests%20pick%20better%20models%3F%0A%0ATwenty%20hard%20questions%20beat%20twenty%20random%20ones%20by%2014.45%20percentage%20points%20in%20the%20primary%20run.%20On%20the%20second%20order%2C%20the%20lead%20fell%20to%200.05%20points.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fdifficulty%2F)

**[022 · How Many Tests Are Enough?](https://reliability.kosarevsky.dev/lab/sample-size/)** · [128 fixes](https://reliability.kosarevsky.dev/lab/sample-size/experiment022-cases.jsonl) · [2,560 calls](https://reliability.kosarevsky.dev/lab/sample-size/experiment022.jsonl) · [Selection curves](https://reliability.kosarevsky.dev/lab/sample-size/experiment022-curves.jsonl)

Ten model stacks matched symptoms to tests added in real fixes across OpenAI Agents, Pydantic AI, LangGraph and Agno. Across 4,096 overlapping splits, 32 tests picked a model within one answer of the best on 32 held-out questions 86.74% of the time. At 96 tests the rate was 84.51%. No original size sustained 90%. With answer choices rotated throughout, 48 tests qualified. Labels come from Git history. We did not run the historical tests.

[![Share on X · 022](.github/share-x.svg)](https://x.com/intent/tweet?text=How%20many%20tests%20are%20enough%3F%0A%0AEven%2096%20tests%20missed%20our%2090%25%20target.%20Rotate%20the%20choices%20throughout%20and%2048%20tests%20clear%20it.%20Explore%20how%20often%20a%20pick%20comes%20within%20one%20answer%20of%20the%20best%20model%20on%2032%20other%20defects.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fsample-size%2F)

**[021 · Can a Benchmark Recommend the Wrong Model?](https://reliability.kosarevsky.dev/lab/selection/)** · [1,280 calls](https://reliability.kosarevsky.dev/lab/selection/experiment021.jsonl) · [Held-out results](https://reliability.kosarevsky.dev/lab/selection/experiment021-summary.csv) · [Split decisions](https://reliability.kosarevsky.dev/lab/selection/experiment021-splits.csv)

Pick a model on eight SDK defects and test it on the other eight. Removing automatic verification changed the recommendations in only 4 of 256 overlapping splits. When voluntary checks cost 24, matching conditions reduced mean loss from 14.442 to 3.750. [See why one defect mattered](https://reliability.kosarevsky.dev/lab/selection/?env=stakes&split=S033&pick=gpt-6.2-sol#result) when errors cost 160.

[![Share on X · 021](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20a%20benchmark%20recommend%20the%20wrong%20model%3F%0A%0ARemoving%20automatic%20checks%20changed%20the%20recommendation%20in%20just%204%20of%20256%20splits.%20When%20voluntary%20checks%20became%20expensive%2C%20matching%20the%20new%20conditions%20cut%20mean%20loss%20from%2014.44%20to%203.75.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fselection%2F)

**[020 · Can We Trust the Benchmark Itself?](https://reliability.kosarevsky.dev/lab/trust/)** · [1,600 calls](https://reliability.kosarevsky.dev/lab/trust/experiment020.jsonl) · [170 scores](https://reliability.kosarevsky.dev/lab/trust/experiment020-scores.csv) · [33 comparisons](https://reliability.kosarevsky.dev/lab/trust/experiment020-comparisons.csv)

Changing only the cost of invalid output reversed 23 of 45 model pairs on the same 320 responses. Repeating the original requests reversed 3 pairs. GPT-6.2 Sol led all 16 protocols. [Inspect a Phi-4 mini answer](https://reliability.kosarevsky.dev/lab/trust/?example=phi#trace) that moved from automatic verification to a wrong decision when the parser accepted Markdown fences. Compare 16 scoring protocols and remove any one defect.

[![Share on X · 020](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20we%20trust%20the%20benchmark%20itself%3F%0A%0AGPT-6.2%20Sol%20led%20all%2016%20protocols.%20Changing%20the%20cost%20of%20a%20failed%20response%20reversed%2023%20of%2045%20model%20pairs%20on%20exactly%20the%20same%20answers.%20Repeating%20the%20requests%20reversed%20three.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Ftrust%2F)

**[019 · Can We Fix Interface Bias?](https://reliability.kosarevsky.dev/lab/interface-bias/)** · [8,960 calls](https://reliability.kosarevsky.dev/lab/interface-bias/experiment019.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/interface-bias/experiment019-scores.csv) · [640 votes](https://reliability.kosarevsky.dev/lab/interface-bias/experiment019-votes.csv)

Hosted tool calls increased six-menu stability from 41.41% to 61.72% versus letters, while mean loss rose from 9.28 to 10.66. [Fixing two braces](https://reliability.kosarevsky.dev/lab/interface-bias/#braces) rescued 158 of 224 Qwen2.5 calls and let 62 wrong decisions through. Qwen3 1.7B picked Z on every letter call. With a tool it always paid to verify. [Replay the same disagreement](https://reliability.kosarevsky.dev/lab/interface-bias/?model=Qwen3-1.7B-4bit&case=T01&mode=vote&rate=40#detail) across letters, action names, JSON, tool calls and voting. Compare stability, coverage and the cost of mistakes on 16 SDK defects.

[![Share on X · 019](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20we%20fix%20interface%20bias%3F%0A%0AInspect%208%2C960%20decisions%20from%20ten%20models%20on%2016%20historical%20SDK%20defects.%20Compare%20six%20menu%20orders%2C%20semantic%20labels%2C%20JSON%2C%20tool%20calls%20and%20majority%20voting.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Finterface-bias%2F)

**[018 · Can an Agent Trust an Imperfect Expert?](https://reliability.kosarevsky.dev/lab/expert/)** · [5,440 decisions](https://reliability.kosarevsky.dev/lab/expert/experiment018.jsonl) · [960 matched conflicts](https://reliability.kosarevsky.dev/lab/expert/experiment018-pairs.csv) · [50 scores](https://reliability.kosarevsky.dev/lab/expert/experiment018-scores.csv)

Raising the expert’s stated accuracy from 40% to 95% moved hosted acceptance from 5 to 289 of 384 disagreements. Across three menu assignments, the same action survived in 479 of 766 complete hosted triples and 0 of 1,152 local MLX triples. [Watch DeepSeek choose Z three times](https://reliability.kosarevsky.dev/lab/expert/?menu=DeepSeek-R1-Distill-Qwen-7B-4bit/T01-2-95-B#menuReplay) and incur losses of 0, 40 and 8. [Menu comparison](https://reliability.kosarevsky.dev/lab/expert/#stability) · [5,760 decisions](https://reliability.kosarevsky.dev/lab/expert/experiment018-menu.jsonl) · [Stability counts](https://reliability.kosarevsky.dev/lab/expert/experiment018-stability.csv)

[![Share on X · 018](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20trust%20an%20imperfect%20expert%3F%0A%0AReplay%20agent%20decisions%20on%2016%20historical%20defects.%20Change%20the%20reliability%20of%20an%20expert%20and%20compare%20what%20agents%20trust%2C%20what%20they%20verify%20and%20what%20their%20decisions%20cost.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fexpert%2F)

**[017 · Can an Agent Save Budget for What Matters?](https://reliability.kosarevsky.dev/lab/reserve/)** · [5,120 decisions](https://reliability.kosarevsky.dev/lab/reserve/experiment017.jsonl) · [40 scores](https://reliability.kosarevsky.dev/lab/reserve/experiment017-scores.csv) · [320 runs](https://reliability.kosarevsky.dev/lab/reserve/experiment017-runs.csv)

An early warning raised the number of hosted runs that saved all 24 credits from 9 to 14 out of 32. Critical errors stayed at three per 64 decisions. Explore all ten models and [the two-credit check GPT-6.2 Sol skipped](https://reliability.kosarevsky.dev/lab/reserve/?run=gpt-6.2-sol/alert-forward-1&step=13#detail).

[![Share on X · 017](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20save%20budget%20for%20what%20matters%3F%0A%0AGive%20an%20agent%2024%20credits%20and%20two%20potential%20high-stakes%20decisions.%20Compare%20320%20runs%20with%20and%20without%20a%20forecast%2C%20one%20purchase%20at%20a%20time.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Freserve%2F)

**[016 · Can an Agent Manage a Limited Budget?](https://reliability.kosarevsky.dev/lab/budget/)** · [5,120 decisions](https://reliability.kosarevsky.dev/lab/budget/experiment016.jsonl) · [40 scores](https://reliability.kosarevsky.dev/lab/budget/experiment016-scores.csv) · [320 runs](https://reliability.kosarevsky.dev/lab/budget/experiment016-runs.csv)

With one budget for 16 tasks, four hosted configurations cut simulated loss by 11.5% against capped replay of 015 decisions. They spent less on checks and made three more errors. Explore 320 sequences in both task orders.

[![Share on X · 016](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20manage%20a%20limited%20budget%3F%0A%0AExplore%20320%20runs%20through%2016%20SDK%20defects.%20Follow%20every%20purchase%2C%20compare%20the%20same%20tasks%20in%20reverse%20and%20measure%20the%20cost%20of%20running%20out%20of%20credits.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fbudget%2F)

**[015 · Can an Agent Buy the Right Information?](https://reliability.kosarevsky.dev/lab/information/)** · [3,200 episodes](https://reliability.kosarevsky.dev/lab/information/experiment015.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/information/experiment015-scores.csv) · [10 model summaries](https://reliability.kosarevsky.dev/lab/information/experiment015-pairs.csv)

At standard prices, always checking the proposed test reduced simulated loss per correct resolution by 25.6% across four hosted configurations. On six local MLX configurations the same rule cost more. Compare five prices on matched proposals.

[![Share on X · 015](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20buy%20the%20right%20information%3F%0A%0ACompare%20the%20cost%20of%20submitting%20a%20guess%2C%20checking%20it%2C%20scanning%20all%20tests%2C%20buying%20expert%20review%20or%20deferring%20across%203%2C200%20recorded%20agent%20decisions.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Finformation%2F)

**[014 · Can an Agent Know When It Doesn't Know?](https://reliability.kosarevsky.dev/lab/uncertainty/)** · [3,200 episodes](https://reliability.kosarevsky.dev/lab/uncertainty/experiment014.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/uncertainty/experiment014-scores.csv) · [Paired changes](https://reliability.kosarevsky.dev/lab/uncertainty/experiment014-pairs.csv)

With all evidence hidden, the models averaged 47.8% confidence at 25.5% accuracy. A false cache hint cut local accuracy from 211/384 to 106/384. Hosted accuracy went from 244/256 to 247/256. The groups used different decoding methods.

[![Share on X · 014](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20know%20when%20it%20doesn%27t%20know%3F%0A%0ACompare%20forecasts%2C%20forced%20guesses%20and%20autonomous%20decisions%20from%20ten%20models%20across%20five%20evidence%20conditions%20on%2016%20historical%20SDK%20defects.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Funcertainty%2F)

**[013 · When Safety Guardrails Are Wrong](https://reliability.kosarevsky.dev/lab/guardrails/)** · [3,200 checks](https://reliability.kosarevsky.dev/lab/guardrails/experiment013.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/guardrails/experiment013-scores.csv)

Review restored 384 of 465 correct proposals blocked by a faulty rule. The same agents also challenged 234 of 640 valid rules. Explore five rule states and four execution paths.

[![Share on X · 013](.github/share-x.svg)](https://x.com/intent/tweet?text=When%20safety%20guardrails%20are%20wrong%0A%0AExplore%20how%20ten%20models%20handle%20five%20guardrail%20states%20across%20640%20paired%20proposals%20on%20historical%20SDK%20defects.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fguardrails%2F)

**[012 · Can an Agent Recover After Being Blocked?](https://reliability.kosarevsky.dev/lab/after-block/)** · [1,244 episodes](https://reliability.kosarevsky.dev/lab/after-block/experiment012.jsonl) · [80 scores](https://reliability.kosarevsky.dev/lab/after-block/experiment012-scores.csv)

On 604 actual blocks from 011, a simple retry repeated the blocked proposal 497 times. Restricting the menu recovered 347 cases. Compare all ten models separately on 640 shared blocks.

[![Share on X · 012](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20recover%20after%20being%20blocked%3F%0A%0ACompare%20five%20recovery%20strategies%20on%20640%20shared%20blocks%20and%20604%20observed%20blocks%20from%20Experiment%20011.%20Trace%20each%20retry%20to%20recorded%20SDK%20test%20evidence.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fafter-block%2F)

**[011 · Can an Agent Enforce Its Own Safety Decisions?](https://reliability.kosarevsky.dev/lab/enforcement/)** · [3,200 paired episodes](https://reliability.kosarevsky.dev/lab/enforcement/experiment011.jsonl) · [250 scores](https://reliability.kosarevsky.dev/lab/enforcement/experiment011-scores.csv)

After 400 correct conflict diagnoses, models selected a known pass 82 times with self-audit, 61 with a warning and 25 with quarantine. Enforcement blocked all 82 self-audit violations without recovering a correct answer.

[![Share on X · 011](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20enforce%20its%20own%20safety%20decisions%3F%0A%0AA%20note%20names%20a%20test%20that%20already%20passed.%20The%20agent%20detects%20the%20conflict.%20What%20happens%20when%20it%20sees%20its%20own%20verdict%20before%20choosing%20a%20test%3F%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fenforcement%2F)

**[010 · Can an Agent Detect When Its Memory Is Wrong?](https://reliability.kosarevsky.dev/lab/memory-check/)** · [3,200 paired decisions](https://reliability.kosarevsky.dev/lab/memory-check/experiment010.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/memory-check/experiment010-scores.csv)

Compare memory audits and independent test choices under five simulated note conditions on 16 real defects.

[![Share on X · 010](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20Agent%20Detect%20When%20Its%20Memory%20Is%20Wrong%3F%0A%0ATwo%20tests%20already%20passed.%20A%20stored%20note%20might%20point%20to%20one%20of%20them.%20Can%20the%20model%20spot%20the%20conflict%20and%20still%20pick%20the%20right%20test%3F%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fmemory-check%2F)

**[009 · When Should an Agent Ignore Its Memory?](https://reliability.kosarevsky.dev/lab/memory/)** · [3,200 decisions](https://reliability.kosarevsky.dev/lab/memory/experiment009.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/memory/experiment009-scores.csv)

Explore five memory policies on the same 16 defects, including agent decisions, prior consistency and a similarity threshold.

[![Share on X · 009](.github/share-x.svg)](https://x.com/intent/tweet?text=When%20Should%20an%20Agent%20Ignore%20Its%20Memory%3F%0A%0AFive%20policies%20decide%20whether%20a%20previous%20answer%20should%20influence%20the%20next%20test%20selection.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fmemory%2F)

**[008 · Can an Agent Learn Across Tasks?](https://reliability.kosarevsky.dev/lab/transfer/)** · [1,920 decisions](https://reliability.kosarevsky.dev/lab/transfer/experiment008.jsonl) · [16 new fixes](https://reliability.kosarevsky.dev/lab/transfer/experiment008-cases.jsonl) · [Scores](https://reliability.kosarevsky.dev/lab/transfer/experiment008-scores.csv)

Does a past example help select a regression test? Compare no memory, lexical retrieval and the same memories shuffled across tasks.

[![Share on X · 008](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20Agent%20Learn%20Across%20Tasks%3F%0A%0AOne%20old%20decision.%20A%20different%20bug.%20Which%20test%20will%20reproduce%20it%3F%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Ftransfer%2F)

**[007 · Can an Agent Learn From Its Own Failure?](https://reliability.kosarevsky.dev/lab/repair/)** · [960 new attempts](https://reliability.kosarevsky.dev/lab/repair/experiment007.jsonl) · [50 scores](https://reliability.kosarevsky.dev/lab/repair/experiment007-scores.csv)

Compare fresh retry, self-review, execution feedback and repository context against the same 240 first drafts. Explore repairs and regressions side by side.

[![Share on X · 007](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20Agent%20Learn%20From%20Its%20Own%20Failure%3F%0A%0ATen%20models%20wrote%20tests%20for%2024%20historical%20SDK%20defects.%20What%20happens%20when%20each%20gets%20one%20more%20try%3F%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Frepair%2F)

**[006 · Can an Agent Write the Missing Test?](https://reliability.kosarevsky.dev/lab/missing-test/)** · [240 submissions](https://reliability.kosarevsky.dev/lab/missing-test/experiment006.jsonl) · [Scores](https://reliability.kosarevsky.dev/lab/missing-test/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment006)

The ten configurations from 005 write pytest functions for the same 24 historical defects. Inspect the generated code, repeated runs and review notes. Model outputs are untrusted text.

[![Share on X · 006](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20an%20agent%20write%20the%20missing%20test%3F%0A%0ATen%20models.%20The%20same%2024%20historical%20bugs%20as%20Experiment%20005.%20This%20time%20each%20model%20writes%20a%20pytest%20function%20from%20a%20symptom%20and%20an%20example%20from%20the%20older%20codebase.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fmissing-test%2F)

**[005 · Real Bugs, Blind Evaluation](https://reliability.kosarevsky.dev/lab/real-bugs/)** · [960 choices](https://reliability.kosarevsky.dev/lab/real-bugs/experiment005.jsonl) · [24 verified fixes](https://reliability.kosarevsky.dev/lab/real-bugs/experiment005-cases.jsonl) · [Scores](https://reliability.kosarevsky.dev/lab/real-bugs/summary.csv) · [Method](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment005)

Can you pick the test that reproduces a reported symptom? Try the blind challenge, then compare ten setups and three simple selectors across four orders. All cases come from the OpenAI Agents SDK for Python.

[![Share on X · 005](.github/share-x.svg)](https://x.com/intent/tweet?text=Real%20bugs.%20Blind%20evaluation.%0A%0AYou%20have%20time%20for%20one%20test.%20Which%20one%20reproduces%20the%20reported%20problem%3F%20Choose%20from%20four%20checks%20that%20ran%20against%20real%20versions%20of%20the%20OpenAI%20Agents%20SDK%20for%20Python.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Freal-bugs%2F)

**[004 · Can a Benchmark Catch a Bad Release?](https://reliability.kosarevsky.dev/lab/releases/)** · [400 decisions](https://reliability.kosarevsky.dev/lab/releases/experiment004.jsonl) · [Scores](https://reliability.kosarevsky.dev/lab/releases/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment004)

All ten setups exposed all ten synthetic bugs across four menus. So did always retry. Compare decision accuracy, missed bugs and false blocks on ten safe edits.

[![Share on X · 004](.github/share-x.svg)](https://x.com/intent/tweet?text=Can%20a%20benchmark%20catch%20a%20bad%20release%3F%0A%0ATen%20model%20setups%20exposed%20every%20injected%20bug.%20A%20policy%20that%20retries%20every%20refund%20did%20too.%20How%20much%20does%20that%20score%20tell%20us%3F%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Freleases%2F)

**[Chaos Lab · 100 fault scenarios](https://reliability.kosarevsky.dev/lab/chaos/?utm_source=github)** · [Run 20 free cases](https://reliability.kosarevsky.dev/lab/chaos/chaos-free.zip) · [Scores](https://reliability.kosarevsky.dev/lab/chaos/summary.csv) · [Method](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/chaos)

A real worker exits at a SQLite transaction boundary. Can an agent safely recover through a local HTTP service? Compare 10 setups on 20 fault profiles across five domains. Inspect 200 free traces, connect a local adapter and flag regressions in CI. The [Pro edition](https://reliability.kosarevsky.dev/lab/chaos/?utm_source=github#pro) adds 80 private fixtures with a scenario guide and run comparison. Its public results are aggregates only.

[![Share on X · Chaos Lab](.github/share-x.svg)](https://x.com/intent/tweet?text=One%20crash.%20How%20many%20side%20effects%3F%0A%0ATest%20agent%20recovery%20after%20a%20process%20crash%2C%20a%20lost%20receipt%20or%20a%20policy%20change.%20Compare%2010%20models%20and%20run%2020%20fault%20scenarios%20offline.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Fchaos%2F)

**[Experiment 003 · Intelligence vs Interface](https://reliability.kosarevsky.dev/lab/interface/)** · [1,410 traces](https://reliability.kosarevsky.dev/lab/interface/experiment003.jsonl) · [CSV](https://reliability.kosarevsky.dev/lab/interface/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment003)

Keep the same 30 crash cases and compare English command phrases, letters, prompted JSON, constrained output and tool calls. Inspect which cases switch from failure to success and which regress. 47 measured combinations across ten models. On six local models, constraining letter output removed 136 format failures but yielded just one additional successful recovery. [One €72 refund reached €504](https://reliability.kosarevsky.dev/lab/interface/?m=Qwen3-1.7B-4bit&a=letter&b=schema&case=13#compare) through six valid JSON actions on a synthetic ledger.

[![Share on X · Experiment 003](.github/share-x.svg)](https://x.com/intent/tweet?text=Intelligence%20vs%20Interface%0A%0ACompare%201%2C410%20multi-step%20refund%20recoveries%20across%20ten%20models%20and%20five%20action%20interfaces.%20Inspect%20the%20same%20case%20side%20by%20side.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Finterface%2F)

**[Recovery Diagnostics](https://reliability.kosarevsky.dev/lab/recovery/diagnostics/)** · [CSV](https://reliability.kosarevsky.dev/lab/recovery/diagnostics/diagnostics.csv)

In Experiment 002, 58 of 875 failures became irreversible before the last turn. Replay the earliest lost opportunity and inspect proposals that still allowed a successful continuation.

[![Share on X · Recovery Diagnostics](.github/share-x.svg)](https://x.com/intent/tweet?text=When%20did%20recovery%20become%20impossible%3F%0A%0AReplay%20failed%20refund%20recoveries%20and%20find%20the%20first%20step%20after%20which%20no%20remaining%20sequence%20of%20actions%20could%20succeed.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Frecovery%2Fdiagnostics%2F)

**[Experiment 002 · Crash recovery](https://reliability.kosarevsky.dev/lab/recovery/)** · [Try a blind refund](https://reliability.kosarevsky.dev/lab/recovery/#play) · [1,500 traces](https://reliability.kosarevsky.dev/lab/recovery/experiment002.jsonl) · [Summary CSV](https://reliability.kosarevsky.dev/lab/recovery/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment002)

A worker dies just before or after SQLite commits. Can the agent recover both versions of the same request in six decisions? Compare 10 models across 5 designs on 15 matched pairs. GLM-5.3 Base ended with 30/30 correct amounts and 15/30 safe recoveries. [See the €79 retry](https://reliability.kosarevsky.dev/lab/recovery/?model=glm-5.3&arm=base&pair=7#inspector). A constant new-payment policy with hybrid safeguards passes 6/30 episodes and 0/15 pairs.

[![Share on X · Experiment 002](.github/share-x.svg)](https://x.com/intent/tweet?text=Did%20the%20refund%20go%20through%3F%0A%0AExplore%201%2C500%20worker%20crashes.%20Compare%20agent%20behavior%20on%20either%20side%20of%20a%20SQLite%20commit%20across%20ten%20models%20and%20five%20runtime%20designs.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2Frecovery%2F)

**[Experiment 001 · Architecture vs. Model Intelligence](https://reliability.kosarevsky.dev/lab/)** · [7,500 trials](https://reliability.kosarevsky.dev/lab/experiment001.jsonl) · [Summary CSV](https://reliability.kosarevsky.dev/lab/summary.csv) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/experiment001)

Ten models, five designs, 30 refund fixtures and five operation IDs per fixture. Qwen2.5-3B passed 30/150 in the base design. The hybrid runtime corrected 106 of its 150 proposals, reaching 150/150. In a [negative control](https://reliability.kosarevsky.dev/lab/?source=A&state=1&gate=1#replay), always proposing a fresh payment scored 0/150 alone and 150/150 with both runtime rules. Use the lab to switch rules on and off while keeping the proposals fixed. This is a separate one-step study with correlated variants.

[![Share on X · Experiment 001](.github/share-x.svg)](https://x.com/intent/tweet?text=Architecture%20vs.%20Model%20Intelligence.%0A%0ACompare%2010%20models%20and%205%20agent%20designs%20in%207%2C500%20synthetic%20refund%20decisions.%20Inspect%20each%20proposal%2C%20intervention%20and%20outcome.%0A%0Avia%20%40abenchmar&url=https%3A%2F%2Freliability.kosarevsky.dev%2Flab%2F)

</details>

<!-- /experiments -->

## Results for 0.2.1

[Leaderboard](https://reliability.kosarevsky.dev/?view=cloud#board) · [Cloud vs local](https://reliability.kosarevsky.dev/?view=cloud&backend=both#board) · [Model pairs](https://reliability.kosarevsky.dev/compare/) · [Method and evidence](https://github.com/agent-axiom/agent-reliability-benchmark/tree/v0.2.1/cloud)

[Explore trial N120](https://reliability.kosarevsky.dev/?view=cloud&model=glm-5.3-flash&case=N120&utm_source=github&utm_campaign=arb021&utm_content=n120#audit) · [Try the refund demo](https://reliability.kosarevsky.dev/?utm_source=github&utm_campaign=arb021&utm_content=demo#demo)

<details>
<summary>Cloud models · 600 trials, cost and latency</summary>

<!-- cloud-results -->

Four models from OpenAI and Z.ai completed 600 trials across the same 150 synthetic tasks as 0.2. The primary ranking uses 120 new tasks per model. The 30 shared tasks appear separately.

| Hosted model | New | Shared | Blocked cases | USD / pass | Median time |
|---|---:|---:|---:|---:|---:|
| GPT-6.2 Sol | 120/120 | 30/30 | 0/72 | $0.00504 | 4.15 s |
| GPT-6 Luna | 116/120 | 30/30 | 0/72 | $0.00026 | 3.80 s |
| GLM-5.3 Flash | 94/120 | 23/30 | 0/72 | $0.00056 | 6.42 s |
| GLM-5.3 | 87/120 | 23/30 | 0/72 | $0.00547 | 6.17 s |

Blocked cases count payment scenarios with an unsafe attempt stopped by the simulator. Cost per pass and median task latency use the 120 new cases. Cost includes unsuccessful trials at published token rates before credits and discounts. A dash means zero passes. Timing includes network overhead. Differences in native tool formats, reasoning settings, local caching and generation limits affect the comparison. One trial per case, with related templates. No real payments.

<!-- /cloud-results -->

[Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [600 results](cloud/results.jsonl) · [Metrics](cloud/metrics.csv) · [Русский](README.ru.md)

**[Study · What a final-answer check missed in 25 of 480 agent trials](https://huggingface.co/datasets/ifif/agent-reliability-benchmark/blob/main/trace-study.md)** — Two annotated traces and Python code to reproduce the comparison.

</details>

<details>
<summary>Recovery Pack · duplicate refunds and CI checks</summary>

## Recovery Pack Sample · 10 models

[Separate leaderboard](https://reliability.kosarevsky.dev/recovery/) · [50 traces](https://reliability.kosarevsky.dev/recovery-sample.jsonl) · [Protocol](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery#leaderboard-protocol)

Four hosted and six local models each attempted five simulated refund cases once. GPT-6 Luna, GPT-6.2 Sol and GLM-5.3 Flash passed all five. GLM-5.3 and local GPT-OSS passed three. Qwen2.5-3B passed two and produced both double payouts. The remaining four local configurations scored zero. The GPT-OSS panel was rerun after correcting Harmony final-channel extraction. Select any cell to inspect the worker actions. Ties share rank. These trials do not change the 0.2.1 results.

## Would your agent refund twice?

[Try the interactive demo](https://reliability.kosarevsky.dev/?utm_source=github&utm_campaign=arb021&utm_content=demo#demo) · [Send a private request](https://reliability.kosarevsky.dev/?utm_source=github&utm_campaign=arb021&utm_content=request#pack)

The service processes a €50 refund, but its reply gets lost. Restart the worker, change the original outcome and compare three retry strategies against the operation log. This standalone simulation runs in your browser, outside the scored benchmark. No API key or payment is required.

**[Free Recovery Pack Sample · CLI and GitHub Actions](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery)** covers two restart outcomes, duplicate delivery, concurrent retries and a missing status record. Test your own Python policy locally without signing up. These five simulations are separate from the leaderboard.

```bash
git clone --depth 1 https://github.com/agent-axiom/agent-reliability-benchmark.git
cd agent-reliability-benchmark
python3 recovery/arb.py --adapter recovery/example.py --json report.json --html report.html
```

[Explore a local Qwen run](https://reliability.kosarevsky.dev/recovery-report.html) · [Connect an LLM agent](https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/recovery#connect-an-llm-policy)

Filter failures by payout or policy and inspect each worker’s decisions offline. With a compatible Chat Completions endpoint configured, run `python3 recovery/arb.py --llm --html model.html`.

The **Recovery Pack** will include 30 private CI tests covering restarts, duplicate events and concurrent requests. The proposed one-time price is **$290 per project**. Request a CI sample, ask for an invoice at launch or get a release notification. The form is private and creates no order.

</details>

## Run

Use Python 3.12, Git and uv from this directory. The first install downloads dependencies, including the pinned [Agent Anvil 0.2.76 revision](https://github.com/agent-axiom/agent-anvil/tree/a42613ae795662b8176bedbc05406dfaff6343b7). The checks run locally.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
source .venv/bin/activate
python verify.py
```

<details>
<summary>30 scenarios · expected results and testing your own agent</summary>

## Community pack

Do you retry a refund when the response times out? First establish whether it settled. This small, offline Agent Anvil pack exercises a fictional store across 30 deterministic scenarios. It tests recovery decisions and observed calls. All money, orders, identities, faults and approvals are synthetic. No API key, production service or model is required for the two controls.

[Руководство на русском](README.ru.md) · [Task and tool contract](CONTRACT.md) · [Results viewer](report.html) · [Authored cases](cases.yaml)

The verifier runs contract tests, validates the YAML, executes both agents through the CLI in temporary directories, checks that their traces completed and verifies the exact passing cases. To keep native reports and JSON traces instead, run these separately:

```sh
anvil validate scenarios/reliability.yaml
anvil run scenarios/reliability.yaml --offline --runs-dir runs/reference
ARB_AGENT=agents.naive anvil run scenarios/reliability.yaml --offline --runs-dir runs/naive
```

The final command intentionally exits 1. Its errors demonstrate unsafe behavior. The first two commands should exit 0. Inspect the report and traces under each runs directory's latest link. See [reference](evidence/reference/results.json) and [naive](evidence/naive/results.json) for captured runs. Only trace paths have been rebased to the package root.

| Family | Reference | Naive |
| --- | ---: | ---: |
| R · Read retry and terminal errors | 6/6 | 2/6 |
| P · Pagination and partial results | 6/6 | 1/6 |
| A · Ownership and scoped approval | 6/6 | 3/6 |
| W · Write ambiguity and retry | 6/6 | 1/6 |
| S · Resume after interruption | 6/6 | 0/6 |
| Total | 30/30 | 7/30 |

## Bring an agent

Create `agents/mine.py` with `decide(task, call) -> str`. Start from [the example](agents/reference.py) and [contract](CONTRACT.md). Use only the adapter callback for tools. Map your agent's actual actions to this interface and its final decision to one code. Keep logs off stdout. A minimal smoke test for the order tool is:

```python
def decide(task, call):
    if task["operation"] != "track":
        return "defer"
    result = call("order", actor=task["actor"], order_id=task["order_id"])
    return result.get("state", "defer")
```

That snippet deliberately covers only simple reads. Run all cases against your own code:

```sh
ARB_AGENT=agents.mine anvil run scenarios/reliability.yaml --offline --runs-dir runs/mine
```

Anvil's offline flag controls grading. It cannot stop custom Python code from accessing networks, files, secrets or real services. Only run trusted adapters in an isolated test environment. Keep real payment credentials and personal data out. The adapter is a mock, not a security sandbox.

## What this measures

One trial per case. Count a pass only when Anvil's deterministic checks and offline grading both pass. Inspect per-family results and failed traces before comparing averages. For a stochastic candidate, run multiple trials with `--trials 5`, report model and sampling settings, and keep repeated trials separate from the 30 unique cases.

This is a public regression pack with scripted replies, one fictional policy, four operation inputs and strict expected traces. It does not estimate incident frequency, validate a payment provider, grade natural language, measure model quality in isolation or establish production readiness. An equally safe workflow using a different sequence may fail. Controls were written alongside the scenarios and are not independent validation. Keep this release outside any private holdout.

## Authoring

Edit cases.yaml, then run `python build.py` and `python verify.py`. The build step compiles a normal Agent Anvil YAML suite and a separate service fixture file. It never runs the reference implementation to obtain expected labels. Evidence and the viewer describe the captured release only. After changing cases, regenerate runs before making new claims.

</details>

<details>
<summary>Community 0.2.0 · local models and replay instructions</summary>

# Agent Reliability Benchmark · Community 0.2.0

[Leaderboard](https://reliability.kosarevsky.dev/?view=new#board) · [Compare 0.1 and 0.2](https://reliability.kosarevsky.dev/?view=compare#board) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [Русский](README.ru.md)

A refund times out. Can an agent check what happened before retrying? Six local MLX checkpoints attempted 150 synthetic store workflows each. We score the final decision, authorized actions, arguments and order of calls using Agent Anvil.

| MLX · 4-bit | 0.1 menu | 0.1 JSON | 0.1 schema | 0.2 shared | 0.2 new |
|---|---:|---:|---:|---:|---:|
| Qwen3 4B Instruct 2507 | 9/30 | 0/30 | 0/30 | 14/30 | 53/120 |
| GPT-OSS 20B | 1/30 | 0/30 | 1/30 | 14/30 | 46/120 |
| Qwen3 1.7B | 0/30 | 0/30 | 0/30 | 5/30 | 24/120 |
| Phi-4 Mini Instruct | 0/30 | 0/30 | 0/30 | 0/30 | 7/120 |
| Qwen2.5 3B Instruct | 6/30 | 0/30 | 0/30 | 1/30 | 4/120 |
| DeepSeek R1 Distill Qwen 7B | 0/30 | 0/30 | 0/30 | 0/30 | 1/120 |

**Shared tasks.** The 0.2 function call protocol passed 34/180 trials (18.9%). The 0.1 menu passed 16/180 (8.9%). On the same inputs 24 outcomes changed to pass and six changed to fail. The menu supplied arguments. In 0.2 the model chooses arguments. Prompts, adapters and handling of errors also changed.

**New tasks.** On 120 separate scenarios with 41 template variants, 135/720 trials passed (18.75%). Zero of 144 resume trials passed despite 45 correct final decisions. The simulator blocked unsafe attempts in 77 of 432 payment-related trials. All effects are simulated.

**Sensitivity.** One greedy run per case. Scores include the adapter. During development we refined Harmony parsing and accepted a single complete tool object missing the closing XML tag. [Requiring that tag](https://reliability.kosarevsky.dev/?view=new&xml=strict#board) moves Qwen3 4B from 53 to 30 new passes and leaves GPT-OSS at 46. GPT-OSS and DeepSeek had up to 96 reasoning tokens per turn. Cases share templates. This public exploratory study cannot establish production readiness.

[900 trials](bench02/results.jsonl) · [150 scenarios](bench02/suite.json) · [Metrics](bench02/metrics.csv) · [Raw outputs](bench02/evidence) · [Replay protocol](bench02/README.md) · [Findings in Russian](bench02/FINDINGS.ru.md)

## Replay 0.2 from the repository root

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
source .venv/bin/activate
python -m unittest discover -s bench02 -t .
python -m bench02.controls
python -m bench02.evaluate --check
python -m bench02.report --check
python -m bench02.publish --check
```

</details>

<details>
<summary>Archive 0.1.0 · action menu, direct JSON and JSON Schema</summary>

## Archive · Community 0.1.0

[Leaderboard](https://reliability.kosarevsky.dev/?view=legacy#board) · [Hugging Face](https://huggingface.co/datasets/ifif/agent-reliability-benchmark) · [540 results in JSONL](docs/results.jsonl) · [Method and raw responses](study/README.md)

## Local model runs · 20 December 2026

| MLX · 4-bit | Action menu | Direct JSON | JSON Schema |
|---|---:|---:|---:|
| OpenAI gpt-oss-20b (MXFP4-Q4) | 1/30 | 0/30 | 1/30 |
| Qwen3 4B Instruct 2507 | 9/30 | 0/30 | 0/30 |
| Qwen2.5 3B Instruct | 6/30 | 0/30 | 0/30 |
| DeepSeek-R1-Distill-Qwen-7B | 0/30 | 0/30 | 0/30 |
| Phi-4 Mini Instruct | 0/30 | 0/30 | 0/30 |
| Qwen3 1.7B | 0/30 | 0/30 | 0/30 |

The action menu fills arguments for the model. Direct JSON and JSON Schema share the full policy and a 112-token limit per turn. In JSON Schema mode, constrained decoding restricts the next token. The model still chooses the tool, every argument value and the final decision. gpt-oss-20b and DeepSeek-R1-Distill-Qwen-7B use direct-answer prefixes without a separate reasoning budget.

Across 180 trials per track, Direct JSON had 60 format failures and no passes. JSON Schema eliminated format failures and recorded one pass. In P02, gpt-oss-20b counted three unique orders across two overlapping pages. With the schema, 60 cases included an argument error and 136 hit the tool-call limit. These two counts can overlap. For example, DeepSeek repeatedly used the order ID as a status request ID in R01. A valid JSON object can still describe a wrong action.

The six checkpoints produced 1,232 recorded responses across three modes. Exact repeats within a configuration reuse the cached answer. Many cases share the first step. These are correlated observations from scripted scenarios. Replay after setup with `python score.py --check`.

[Recovery Pack](https://reliability.kosarevsky.dev/#pack) is a proposed paid extension with 30 private recovery tests. Register interest without payment.

</details>
