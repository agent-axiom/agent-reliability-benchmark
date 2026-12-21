# Experiment 005 · Real Bugs, Blind Evaluation

## Protocol before model inference

Retrospective test selection on OpenAI Agents SDK for Python. Given one manually paraphrased symptom and four test names from one module, spend one test execution. Score a hit only if the chosen test fails against the parent and passes against the fix. Three comparison tests pass against both. Four cyclic orders per case, fresh model calls, no conversation memory. Primary score is defects hit in **all four orders**. Also report single-order accuracy, overall accuracy, changed selections and invalid replies. Invalid choices miss. No best-of-four ranking.

Compare to first option, longest name and word overlap (distinct lower-case ASCII words of at least three letters in common, ties go to first). Uniform random choice has expected accuracy 25% per decision. Each defect is one unit. Order changes are not independent defects. OpenAI strict JSON, GLM single tool, local MLX constrained greedy letters. Test names omit module, class and parameter values. Each model receives neither test code, commits, patches, test status nor answer key. Curator knew the fixes. Public names may occur in training. No double blinding or contamination guarantee.

This tests triage with access to the eventual upstream regression test. It cannot establish autonomous bug discovery, test generation or prospective CI effectiveness. Full original test modules are a separate environment check. A failure there need not be the target defect. No historical production data or private Chaos Lab fixtures.

## Findings

[Try the challenge](https://reliability.kosarevsky.dev/lab/real-bugs/) · [Results and upstream PRs](RESULTS.md) · [Decision log](../docs/lab/real-bugs/experiment005.jsonl) · [Case evidence](../docs/lab/real-bugs/experiment005-cases.jsonl)

GPT-6.2 Sol and GLM-5.3 both selected 24/24 in the initial order. Across all orders the counts fell to 24 and 19 respectively. A word overlap selector scored 4/24. Sampling and presentation vary together. One missed generation counts as a miss. No significance or provider-wide ranking is implied.

## Corpus and replay

We screened 38 candidate commits from [OpenAI Agents SDK for Python](https://github.com/openai/openai-agents-python) at history tip 035b71df3ba5bef27e36aadda8267bbd39b74ca6. We manually selected 24 distinct fixes with a symptom-relevant failing node and at least three distinct stable test names in the same module. Test identifiers are covered by the [upstream MIT notice](UPSTREAM-LICENSE). A module can appear in multiple revisions. This convenience sample favors reproducible defects with descriptive tests.

Controls are stable passing nodes, prioritized by word overlap with the symptom, then identifier. We balanced the target across positions in the first order and rotated all four names left. Cases, prompts and scoring rules were pinned in f940f41 before inference. The historical checks use the fix's test tree against both versions of src, with each version extracted into a fresh temporary directory. The parent module runs separately with its own test tree. An initial run disabled tracing and restricted loopback, disrupting unrelated tests. The published module totals use the corrected environment with SDK test tracing and local sockets. The four selected outcomes per revision were required to agree across both environments.

From repository root, run `python3 experiment005/report.py` to rebuild outputs from frozen evidence without an API key. Run `python3 -m unittest discover -s experiment005` for scoring and prompt checks. For a fresh historical replay use a disposable, isolated machine without secrets, with Python 3.12, git and tar. Review upstream code before executing it. No SDK checkout changes required.

```sh
git clone https://github.com/openai/openai-agents-python.git /tmp/sdk005
python3.12 -m venv /tmp/env005
/tmp/env005/bin/python -m pip install -r experiment005/requirements.txt
/tmp/env005/bin/python experiment005/verify.py /tmp/sdk005 /tmp/run005/confirmed
/tmp/env005/bin/python experiment005/verify.py /tmp/sdk005 /tmp/run005/native
```

Both commands use the corrected environment for new runs. To repeat inference use Chaos Lab's MLX setup, a fresh /tmp/run005/models directory and `python3 experiment005/run.py local /path/to/weights/MODEL /tmp/run005/models` for each local model. Hosted calls cost money. Use `python3 experiment005/run.py hosted /tmp/run005/models --env /path/to/.env` with OpenAI and Z.ai keys and a $5 reservation cap per directory. Reuse the same directory on retry. Then `python3 experiment005/report.py /tmp/run005` replaces the local report. Model outputs may differ.

For a decision ID such as B07-2, rotate the case's tests left by two positions. A through D select the corresponding element. Results use observed fail-to-pass transitions. The pre-inference cases file contains the answers, so use only Episode.messages() to construct blind inputs.

Of the parent modules, 22 passed in full, one path was absent (B18), and B16 had four failures in HTTP close handling, separate from its WebSocket cancellation target. These module checks are not the project's complete CI. We make no claim that the original CI missed all 24 defects.
