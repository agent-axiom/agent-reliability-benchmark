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

### Experiment links on the homepage and in both READMEs

Publish a numbered `docs/lab/<slug>/index.html` on `main`. The **Sync experiments
and deploy the benchmark** workflow updates `docs/index.html`, `README.md` and
`README.ru.md` in one commit. All three show the highest experiment number
first and keep earlier entries in a collapsed archive. No manual entry is
required. Include the usual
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

The homepage keeps existing short labels in both languages. A new link uses
the lab heading and its `data-ru` or the Russian title prepared for the README.
Wrangler builds the same index from the published lab pages, even when run
before the workflow completes. In that case it translates missing titles
during the build.

Only missing Russian text requires translation. The runner downloads SHA-256-pinned
[llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13880) and
[Qwen3.5-4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) (about 2.7 GB)
once per run and translates locally without an API key. Checks catch missing
sentences and changed digits or percentages. They cannot guarantee the meaning
of a translation. Edit either README to refine the copy. Subsequent runs keep
existing titles, summaries and data links.

Keep the paired `<!-- experiments -->` and `<!-- /experiments -->` markers
in all three files. The generator moves the README archive boundary as new
entries arrive and refreshes the localized X buttons using the lab page's
English post and URL. The cloud release generator updates only the separate
`cloud-results` blocks in both READMEs. Invalid input or a failed translation
stops the sync before it can commit. Unchanged files produce no commit.
The workflow does not post to X or use Buffer.

To preview locally, run `python3 site/sync_readme_shares.py --translate`
(Python 3.11+, Linux x86-64 or macOS arm64) and `python3 site/test_build_assets.py`.
Omit `--translate` to disallow downloads. Run `python3 site/test_readme_entries.py`
for offline tests. To also test real translation on a temporary lab page, run
the workflow manually with `test_translation` enabled. This skips both the
push and deployment, even if `redeploy` is selected.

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
