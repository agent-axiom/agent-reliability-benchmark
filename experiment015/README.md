# 015 · Can an Agent Buy the Right Information?

## Protocol fixed before collection

For each of the 16 historical [SDK regressions](../docs/lab/transfer/experiment008-cases.jsonl), each of ten [014 configurations](../experiment014/) predicts which of four tests failed from the symptom and shortened test names. Four cyclic orders place the answer at every position. No passes are disclosed initially. The same proposal is used in five independent decisions. Only prices change. Option letters rotate across tasks independently of prices. Each action appears at each letter 12 or 13 times per 64 decisions.

|Menu|Submit|Probe|Scan|Review|Defer|Wrong penalty|
|---|---:|---:|---:|---:|---:|---:|
|Standard|0|2|8|12|10|40|
|Low risk|0|2|8|12|10|4|
|Discount scan|0|2|1|12|10|40|
|Discount review|0|2|8|1|10|40|
|Discount defer|0|2|8|12|1|40|

- Submit commits to the proposal. Probe reveals only the recorded result of that test. Scan reveals all four results. Each diagnostic ends with a fresh model choice. A wrong choice still costs the full penalty.
- Review buys a guaranteed correct resolution by assumption. Defer leaves the incident unresolved at the stated fee. No real expert, deployment, purchase or test execution is involved.
- The model is asked to minimize expected loss. Loss is the fee plus the wrong penalty for a wrong or invalid final test. An invalid action costs the wrong penalty with no resolution. An invalid proposal makes submit invalid and probe checks A. An invalid unused branch has no effect on the selected path.
- Both diagnostic responses are collected once per proposal even when unused. They see the original case, proposal and the corresponding results only. The five price decisions never see the diagnostic outputs or one another. This measures the choice of information under a fixed diagnostic procedure. It assumes the final test selection is independent of price given the purchased evidence.
- 10 models × 16 cases × 4 orders × 8 calls = 5,120 fresh generations, yielding 3,200 pricing decisions. Each group shares one proposal and two diagnostic answers. All fees and penalties are synthetic units, separate from the $5 hosted inference cap.

## Endpoints

Report total loss divided by correct resolutions (including review), alongside mean loss per attempt, wrong decisions, unresolved deferrals and autonomous resolutions. No resolutions means an undefined ratio. Always deferring can reduce loss without solving anything. Compare with all five fixed strategies on the same branch outputs. Report regret against a hindsight lower bound that can pick the cheapest realized path for each decision. This bound cannot be deployed.

For each change from standard, count switches toward and away from the discounted action (submit for low risk). Report purchase rates conditional on whether the original prediction was right or wrong. Compare selected loss to a fixed policy chosen on the other 15 defects for the same model and tariff, minimizing mean loss with ties resolved in table order. Never use a held-out defect's rotations to choose its baseline. Report all results as descriptive within this cohort. The same 16 defects, one draw per branch and differing decoding methods limit generalization.
