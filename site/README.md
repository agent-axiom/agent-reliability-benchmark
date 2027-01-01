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

Publish the lab page and its entries in `README.md` and `README.ru.md` as
usual. Start each entry with a bold link to the public lab page, then a
summary paragraph. On pushes to `main`, the **Sync README share buttons**
workflow adds or refreshes the localized buttons below the summaries using
the same English post and URL as the lab page.

The workflow checks both languages before pushing a single README-only
commit with the built-in GitHub token. If either entry is missing, the
check fails and nothing is committed. A push completing the missing entry
triggers a fresh check. Unchanged READMEs produce no commit. The workflow
does not post to X or use Buffer. To preview locally, run
`python3 site/sync_readme_shares.py` followed by `python3 site/test_build_assets.py`.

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
