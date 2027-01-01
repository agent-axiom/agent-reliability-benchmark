# Recovery Pack operator guide

The Worker only accepts writes. There is no public inbox, analytics reader or API key in the site. The static leaderboard and the refund simulation work without a database. The form records interest only. No payments, invoices or emails are sent automatically.

## View requests and analytics

In the Cloudflare dashboard, open **D1 → agent-reliability-recovery → Studio**. Open the `requests` table for the private inbox, or use the following queries in the console. Only share the aggregate report. The private table contains work email addresses.

```sql
SELECT created_utc, email, intent, offer, workflow, failure, timeline, source
FROM requests ORDER BY created_utc DESC LIMIT 100;
```

```sql
SELECT source, content, lang, event, SUM(hits) AS total
FROM funnel WHERE day >= date('now','-13 days')
GROUP BY source, content, lang, event ORDER BY 1,2,3,4;
```

From an authenticated shell run the aggregate report with
`npx wrangler d1 execute agent-reliability-recovery --remote --command "SELECT source, event, SUM(hits) AS total FROM funnel GROUP BY 1,2 ORDER BY 1,2"`.

## Interpretation

- Each browser page load can contribute one count per event. Reloads and bots can increase these counts. No session cookie, persistent visitor ID or full referrer is stored by this application.
- `visit` covers the main page. `comparison` is a comparison page. `trace`, `download` and `compare_click` measure use of the benchmark.
- `demo_view` and `offer_view` mean the demo controls or the price entered the viewport. `demo_play` is an interaction. `demo_check` and `demo_both` indicate trying the status check or interacting with both starting states.
- `form_start` is the first input. `request_sample`, `request_invoice` and `request_updates` come from stored submissions. Invoice interest is not a sale. Count actual paying teams separately.
- Only the fixed campaign categories in `docs/recovery.js` are allowed. Use `?utm_source=linkedin&utm_campaign=arb021&utm_content=demo#demo` for example. Attribution is page-level. Blocked telemetry, different languages and multiple visits can make the steps non-monotonic. DNT and GPC suppress analytics and campaign attribution. Explicit requests still work.
- The IP rate-limit key is used by Cloudflare and is not stored in the application tables. Daily cleanup removes records older than 90 days. Access and recovery of provider backups are controlled by the Cloudflare account.

## Sharing the benchmark and experiments on X

The homepage uses the same button as the experiments. The build replaces
`<!-- share-benchmark -->` in `docs/index.html` with a link that uses
`HOME_POST` and the public homepage URL from `site/build_assets.py`.
The RU/EN switch changes the label. The post stays in English and omits
the visitor's leaderboard selections and campaign parameters.

Edit the source pages under `docs/lab/` as usual. The Wrangler build runs
`python3 site/build_assets.py` for local development and deployment. It copies
`docs/` to `.wrangler/lab-assets/` and adds [@abenchmar on X](https://x.com/abenchmar)
to each lab `index.html` that lacks a profile link, including nested pages.
The link follows the first header link. Pages without a header get one.
Existing links, source files and Buffer drafts stay unchanged.

The same build adds a “Share on X” button next to the profile link. Russian
browsers see “Поделиться в X”. The link opens an editable post with the page
heading, a complete finding from `p#finding` or a shorter description,
`@abenchmar` and the public lab URL. Visitor query strings and fragments are
excluded. The reader chooses whether to post. No X credentials are required
to build the site.

### Experiment titles and descriptions on the homepage and in both READMEs

Publish a numbered `docs/lab/<slug>/index.html` on `main`. The **Sync experiments
and deploy the benchmark** workflow updates `docs/index.html`, `README.md` and
`README.ru.md` in one commit. All three show the highest experiment number
first and keep earlier entries in a collapsed archive. On the homepage,
**Show descriptions** reveals the summaries in the selected language.
Include the usual
`AGENT ANVIL / EXPERIMENT 029` badge or a title ending in `· Agent Anvil 029`.
The number can also come from the Russian homepage navigation label.

The generator uses the heading and the page's meta description, falling back
to `p#finding` and then the first paragraph after the heading. It links the
published cases, responses and results files when present. To supply Russian
copy, add `data-ru` to the heading and description, for example

```html
<meta name="description" content="Compare three models." data-ru="Сравните три модели.">
<h1 data-ru="Кто победил?">Who won?</h1>
```

On later pushes, the workflow compares those fields with the last synchronized
copy in `site/experiment_sources.json`. It commits the snapshot alongside the
generated documents. Leave this file to the generator. This comparison covers
multiple commits and retries after a failed run.

- A changed heading updates its README titles and homepage labels. A summary
  edit keeps the existing labels, data links and unrelated editorial copy.
- A change to `p#finding` updates the summary even when the meta description
  stays the same. When both change, the summary includes both. Without an
  explicit finding, the opening paragraph can also supply an updated summary.
- A Russian-only edit updates just the Russian copy. When English changes,
  update its `data-ru` in the same edit or the workflow translates the new text.
- Layout and script changes still trigger deployment without replacing the
  editorial copy. Changes to registered data also run the replay described below.

Wrangler previews pending changes with the same generator and leaves the
tracked documents untouched.

Only missing Russian text requires translation. The runner downloads SHA-256-pinned
[llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13880) and
[Qwen3.5-4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) (about 2.7 GB)
once per run and translates locally without an API key. Checks catch missing
sentences and changed digits or percentages. They cannot guarantee the meaning
of a translation. Manual copy edits in either README or in the homepage survive
until the corresponding experiment field changes again.

Keep the paired `<!-- experiments -->` and `<!-- /experiments -->` markers
in all three files. The generator moves the README archive boundary as new
entries arrive and refreshes the localized X buttons using the lab page's
English post and URL. The cloud release generator updates only the separate
`cloud-results` blocks in both READMEs. Invalid input or a failed translation
stops the sync before it can commit. Unchanged files produce no commit.
The workflow does not post to X or use Buffer.

To preview locally, run `python3 site/sync_readme_shares.py --translate --infer-metrics`
(Python 3.11+, Linux x86-64 or macOS arm64) and `python3 site/test_build_assets.py`.
Omit both flags to disallow downloads. Run `python3 site/test_readme_entries.py`
for offline tests. To test real translation of a new page and a later edit, run
the workflow manually with `test_translation` enabled. This skips both the
push and deployment, even if `redeploy` is selected.

### Updating a finding from data alone

For experiments 001–028, commit the corrected public observations in their
published format. On a push to `main` the sync job checks the file digests in
`site/experiment_data.json` and replays the offline protocols in order in a
temporary directory. This includes downstream checks that use earlier studies
as controls. No model calls, new trials or paid APIs are involved.

Each affected experiment has a specific calculation in `site/findings_*.py`.
The generator reads the replayed tables, renders the primary result in both
languages, checks the numbers and updates the finding on the experiment page.
It also updates known supporting examples and leaves unrelated prose alone.
Both READMEs and the homepage receive the new finding. The workflow commits
the pages, derived tables, generated reports and snapshots together. If the
reported metrics stay the same, a later replay can leave the text unchanged.

For example, correcting a recorded answer in
`docs/lab/prior/experiment028.jsonl` also requires the matching prediction and
correctness in that row. Replay verifies those fields against the frozen cases
and regenerates the scores and split comparisons. Editing just a generated
score to contradict the observations stops publication. A missing input or a
broken protocol pin also stops publication. Resolve the evidence or version
the study instead of changing a frozen checksum to make the check pass.

Individual replay workflows still require a clean diff on pull requests. On
a push to `main` they allow pending generated files only for verified input
changes with unedited prior outputs. The 006 transcript embeds a derived
`selection_hits` count from 005. Only that field may change during a replay
of corrected 005 responses. To prepare a PR locally, run the normal sync
command above and include its generated files in the PR.

### Registering a new experiment automatically

Push a numbered page and its observations to `main`. The sync creates
`experimentNNN/replay.py` from the [offline template](replay_template.py)
if the script is missing. It keeps any script you already supplied.

1. Add the [numbered lab page](#experiment-titles-and-descriptions-on-the-homepage-and-in-both-readmes) at
   `docs/lab/<slug>/index.html` with an experiment badge, an `h1` and a short
   introduction. Use lowercase letters, digits and hyphens in the slug.
2. Put one JSON object per recorded response in
   `docs/lab/<slug>/experimentNNN.jsonl`. Match the page number, including
   leading zeros. If the page arrives first, the sync prepares the script
   and waits for observations before verifying and registering it.

The generated script writes `experimentNNN-counts.json` with the metric,
totals and groups. It also writes a bilingual `experimentNNN-finding.json`
when the observations support a finding. For simple outcomes it counts
every record, including IDs repeated across models.

- A single boolean `correct`, `passed` or `hit` field on every record yields
  the number of true values out of all records.
- Integer `hits` and `calls` on every record yield the sum of each column
  when `0 <= hits <= calls` and `calls > 0`.

#### Metrics from an experiment description

Describe the primary measure on the lab page, in
`experimentNNN/PROTOCOL.md` or in `experimentNNN/README.md`. The generated
replay reads English and Russian definitions. Put the population, filter and
grouping in the same sentence as the measure. Use actual field names, or
readable names such as “response time” for `response_time` when unambiguous.

For example, a study can record several attempts per model call.

```jsonl
{"model":"A","attempts":[{"wait_ms":5},{"wait_ms":25}]}
{"model":"B","attempts":[{"wait_ms":40}]}
```

Either “We measure the median attempts.wait_ms by model.” or
“Основная метрика — медиана attempts.wait_ms по моделям.” gives an overall
median of 25 across three attempts, with medians of 15 and 40 by model.
A dotted path can address an object or one top-level array of objects.
Referencing that array in the metric pools its elements, repeating parent
fields for each element. Each record must then have a nonempty array.

For another study, the experiment README could contain these two sentences.

```text
Primary metric: percentage of trials where status is "ok" and latency_ms <= 500.
Secondary metric: mean(cost_usd) where status == "ok" by model.
```

The percentage uses all trials as its denominator. The cost calculation
only includes successful trials. One primary metric drives the bilingual
finding. Up to seven secondary measures are saved alongside it in
`experimentNNN-counts.json`, with source names, normalized expressions,
filters, group results and sample sizes. The public summary rounds to
eight significant digits. The JSON retains the computed numeric values.

The [prose parser](replay_prose.py) also recognizes sums, extrema,
percentiles, counts, distinct values, shares, weighted averages, ratios of
sums, MAE and RMSE. For other combinations, write a formula in the metric
sentence, for example `Primary metric: sqrt(mean((prediction - truth) ** 2)).`
The [offline interpreter](replay_measure.py) supports arithmetic, squares,
`abs`, `sqrt`, `where(test, yes, no)`, comparisons, boolean conditions and
`field("timing.elapsed_ms")`. Aggregates include `count()`, `count(test)`,
`rate(test)` (0 to 1), `distinct`, `min`, `max`, `sum`, `mean`, `weighted_mean`,
`median`, `p95` and `quantile(x, q)` with linear interpolation at `(n - 1) * q`.
Use a decimal point, quote string values and put `where` before `by`.

The sync checks definitions against the data before using the usual schema
fallback. A definition change alone triggers replay, including a definition
added later. Generated findings and fenced code blocks are excluded from
the description fingerprint. Conflicting or unresolved explicit definitions,
missing fields, empty cohorts, invalid arithmetic and the loss of a registered
primary metric stop publication. The parser uses a bounded grammar. For
designs outside it, supply a custom replay. Metric calculation runs locally
without a model and never executes descriptions or observations as code.

#### Local model fallback

The sync on `main` enables `--infer-metrics`. It uses the same pinned Qwen3.5-4B
and llama.cpp download as translation, once per job and only when needed.
No hosted inference API or key is required. Local runs use your CPU. GitHub
Actions runs the model on the runner, inside the sync job.

The fallback applies to scripts generated from the current template. It runs
when a single primary description falls outside the prose grammar, or when
the observations have no recognized protocol and the authored text may
explain the metric. Use the field names and put the whole definition in one
passage. For example, a protocol with fields `tokens`, `seconds` and `model`
can say “Divide the sum of tokens by the sum of seconds, separately for each
model.” The expected calculation is `sum(tokens) / sum(seconds)` grouped by
`model`.

1. The generator supplies authored text, column paths and types to the model.
   Recorded answers and values stay out of the prompt. The first call cites
   the relevant passage and proposes an expression, filter and grouping.
2. A second call to the same model derives the formula from that passage
   without seeing the proposal. The normalized calculations must agree.
   The offline interpreter checks the references against the passage and
   evaluates the plan on the full dataset, including each group.
3. The sync stores a verified plan in `experimentNNN/replay-plan.json` and
   runs the standalone replay twice. Changes to observations reuse the plan
   offline. A change to the description triggers recognition again. A
   supported explicit metric takes precedence over an inferred plan.

Matching outputs do not guarantee a correct interpretation. Review the
formula and sample sizes in `experimentNNN-counts.json`. To correct the
method, write an explicit formula in the source description. Conflicting
protocols, malformed formulas and invalid evidence stop the sync. If the
model abstains on an unlabelled study, the initial registration retains the
author's copy and records a null proposal. A new description can resolve it
later. An unresolved explicit metric, a rejected proposal or a model runtime
error blocks publication. Author-supplied replay scripts remain unchanged.

#### Recognized study designs

The generator bundles the reviewed calculations into a standalone script.
It identifies the design from the fields, trial conditions and matched
observations. The example numbers below identify the reference studies.
Changing a page's number or URL does not select a formula.

| Reference | Primary calculation |
| --- | --- |
| 004 | Model–defect pairs exposing a new release violation in the original menu and across all menu orders |
| 005 | Correct test selection in the original order and in all four rotations |
| 006 | Generated tests passing on the fix and confirmed reproductions after five paired runs and review |
| 007 | Confirmed reproductions by repair strategy, with matched first drafts when available |
| 010 | Correct memory audit and test selection together on every rotation of a model–defect pair |
| 011 | Known passing tests selected after a correctly detected conflict, by policy |
| 012 | Repeated blocked choices and successful recovery on observed local trials |
| 013 | Correct choices restored after false blocks and appeals against valid rules |
| 020 | Pairwise rank reversals after a penalty change and after repeat requests, excluding ties |
| 021 | Changes in the set of winners and held-out losses across all 256 stratified splits, sharing ties equally |

For the rotated test choices in 005, include `experimentNNN-cases.jsonl` with
the four test names, expected failing test and before/after outcomes. The
original 005 request panel also has a frozen answer key. It is used only
when the request metadata matches its recorded fingerprint. Adding the
case file later triggers a replay. The repair calculation uses the first
drafts from 006 only for matching models, revisions and cases. Generated
test source stays inert. The ranking and selection protocols require the
complete ten-model, sixteen-case design at both advice rates.

The [early](replay_early.py), [middle](replay_mid.py) and [late](replay_late.py)
calculations reproduce these primary findings. The original experiments
retain their own scripts and supporting analyses. Unknown formats keep the
authored text on first registration. Subsequent changes without a supported
finding, inconsistent matched observations or conflicting protocols stop
publication.

#### Custom calculations

To extend a generated script, edit `finding(summary, rows)` and keep its
registered output files. To supply a custom protocol from the outset, include
`experimentNNN/replay.py` with any frozen inputs. It runs from the repo root
without arguments using the Python standard library. Write deterministic
results next to the observations as `experimentNNN-<name>.jsonl`, `.json`,
`.csv` or `summary.csv`. The script may also write `experimentNNN/RESULTS.md`.
Never collect new responses during replay.

For a study-specific finding, have the replay write
`experimentNNN-finding.json` from **calculated** values. For example, with
`folder` set to the page directory and `number` a zero-padded string, use

```python
text = {
    "en": f"The agent recovered in {hits} of {total} trials.",
    "ru": f"Агент восстановился в {hits} из {total} испытаний.",
}
(folder / f"experiment{number}-finding.json").write_text(
    json.dumps(text, ensure_ascii=False) + "\n", encoding="utf-8"
)
```

The recalculated finding takes precedence over the page description in
both READMEs and on the homepage. Use plain text with matching numbers.
With `--translate`, the sync can supply missing Russian copy. If a custom
script omits the finding file, the sync can summarize a generated
`experimentNNN-scores.jsonl` with one row per model and equal `calls` per
model, using `hits` and excluding pilots when `role` is present. For a single
group of responses without that score table, it can count a boolean
`correct` or `passed` field.

The sync runs trusted code in a temporary tree, records the files actually
read and written, removes the generated outputs there and repeats the replay.
It checks that the results match, including supplied copies of outputs the
script regenerates. Before committing a new script the sync checks that its
bytes match the template for this lab. Only the lab path enters the template.
It records file hashes in `site/experiment_data.json`. Later changes to inputs,
imported code or earlier controls trigger the affected replays in numeric order.
A missing registered method, conflicting output or modified raw transcript
during replay stops publication.

Preview with `python3 -Es site/sync_readme_shares.py`. Run
`python3 -Es -m unittest discover -s site -p 'test_replay*.py'` to exercise new
registrations and `python3 -Es site/test_experiment_data.py` to check the
original protocols. Both use temporary copies.

### Automatic deployment

On each push to `main`, the workflow synchronizes the experiment links and
compares the built homepage with the [live site](https://reliability.kosarevsky.dev/).
It publishes the tested site when the homepage or a numbered experiment
changes, including additions and edits to previously published results.
Comparing with production covers several commits at once and catches changes
left unpublished by a failed upload.

Keep one `<!-- benchmark-assets -->` in the homepage. The build replaces it
with a SHA-256 digest of the rendered files and their relative paths. This
covers the homepage, non-HTML files at the site root, `docs/assets/`, and
files in `docs/lab/` except those owned by an unnumbered tool. The nearest
lab index determines ownership. A change to a generated share button, a
stylesheet or a data file can therefore trigger deployment on its own.
Edits confined to the repository READMEs, standalone tools or Worker code
leave the deployment unchanged.

The deploy job checks out the exact revision after the sync, tests the Worker,
builds the assets and checks that `main` still points to the tested commit.
It uploads and activates a Worker version without changing custom domains
or scheduled triggers. Only this step uses `CLOUDFLARE_API_TOKEN`, an
Individual Workers Editor token for `agent-reliability-benchmark`. Keep the
secret and the `CLOUDFLARE_ACCOUNT_ID` variable in the `benchmark-production`
GitHub environment, restricted to the `main` branch.

After activation, the workflow checks the public homepage and every numbered
lab page against a fresh build, allowing for CDN propagation and the Cloudflare
analytics script. If verification fails, inspect the active version before
retrying. The check does not roll back a live version.

Run `python3 -Es site/test_deploy_experiments.py` for offline tests.
`python3 -Es site/deploy_experiments.py plan` and
`python3 -Es site/deploy_experiments.py verify` are read-only checks against
production. If the planner finds a malformed or newer live index, investigate
before publishing. To republish the current site with a valid index, run the
workflow from `main` with `redeploy` enabled.

Use the repository's `wrangler.jsonc` with `npx wrangler dev` or
`npx wrangler deploy`. Serving `docs/` directly or overriding the assets
directory with `--assets docs` bypasses the generated pages.
Run `python3 site/test_build_assets.py` to test the build without uploading.

## Validation

Run `node --test site/worker.test.mjs` with Node 24+ and `python site/test_browser.py` with Playwright and Chromium. The latter serves local assets with mocked network responses. Optionally set CHROMIUM_PATH. Deploy only to your own database and domain. Initialize a new D1 binding from `site/schema.sql` before first use.

## Chaos Lab

The lab uses the existing private request endpoint with campaign `chaos`. Its proposed USD 79 price is indicative. It creates no invoice, payment, account or automated delivery. Keep the customer ZIP outside docs and the public repository. Distribute it only through an approved private sales channel.

A privacy-preserving aggregate query for the existing funnel view is:

```sql
SELECT day, source, event, content, SUM(hits) AS hits
FROM funnel
WHERE campaign = 'chaos'
GROUP BY day, source, event, content
ORDER BY day DESC, source, event;
```

A download is a click. Content demo means the free runner, trace means data. Direct ZIP links outside the lab page bypass this counter. A request is an expression of interest. Neither is a purchase or a unique person. DNT, GPC and blocking can suppress events. Do not infer installation or conversion rates without a separate opt-in signal.
