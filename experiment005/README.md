# Experiment 005 · Real Bugs, Blind Evaluation

## Protocol before model inference

Retrospective test selection on OpenAI Agents SDK for Python. Given one manually paraphrased symptom and four test names from one module, spend one test execution. Score a hit only if the chosen test fails against the parent and passes against the fix. Three comparison tests pass against both. Four cyclic orders per case, fresh model calls, no conversation memory. Primary score is defects hit in **all four orders**. Also report single-order accuracy, overall accuracy, changed selections and invalid replies. Invalid choices miss. No best-of-four ranking.

Compare to first option, longest name and word overlap (distinct lower-case ASCII words of at least three letters in common, ties go to first). Uniform random choice has expected accuracy 25% per decision. Each defect is one unit. Order changes are not independent defects. OpenAI strict JSON, GLM single tool, local MLX constrained greedy letters. Test names omit module, class and parameter values. Each model receives neither test code, commits, patches, test status nor answer key. Curator knew the fixes. Public names may occur in training. No double blinding or contamination guarantee.

This tests triage with access to the eventual upstream regression test. It cannot establish autonomous bug discovery, test generation or prospective CI effectiveness. Full original test modules are a separate environment check. A failure there need not be the target defect. No historical production data or private Chaos Lab fixtures.
