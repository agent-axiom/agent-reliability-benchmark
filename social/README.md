# Announcing a benchmark result on X

## Review a new experiment in Buffer

After the lab page goes live, open **Publish → X channel → Drafts** in Buffer. Check the announcement and choose **Add to Queue** to approve it for the next free slot. Edit the draft first if needed. Leaving it in Drafts keeps it unpublished. Buffer handles delivery on Tuesdays and Thursdays at 19:00 in Europe/Moscow. See [Buffer's draft instructions](https://support.buffer.com/en-us/articles/saving-and-scheduling-draft-posts-CBLXg1yFXp).

The [Buffer X drafts workflow](../.github/workflows/buffer-drafts.yml) looks for new experiment numbers starting at 029 on pushes to the lab on `main`. It runs another scan every four hours for deployments that follow the commit. It also supports manual scans on `main`. No extra model or API key is required.

* Keep the lab's existing `docs/lab/<slug>/index.html` format. The title ends with `Agent Anvil NNN` and the badge says `AGENT ANVIL / EXPERIMENT NNN`. Use the same three-digit number in both.
* The draft uses the English heading, the complete `p#finding` text and the lab URL. Keep the key result and any necessary qualification together. If the finding is missing, unsafe or too long, the generator tries the page description and then a brief invitation. The final text must pass the 280-character and single-link checks.
* The public page must match the number and generated text in the repository. A failed scan keeps the previous successful commit as its checkpoint. When deployment catches up, the next scan checks again. This also catches multiple releases between scans.
* The scanner skips previously processed numbers and matching links in Buffer history, including drafts. It never overwrites reviewer edits. The [only mutation in the draft job](./buffer_drafts.py) sets `saveToDraft: true` and omits the publication date. It never creates an approval file or calls the queue workflow.

## Optional manual approval by commit

Use the separate **Buffer X queue** workflow only for a final text you are ready to schedule. If there is already a draft, review that draft in Buffer instead.

1. Publish the experiment's lab page. Check the numbers, limitations and link in the proposed text. The workflow checks the page identity only.
2. Add one new `social/approved/NNN.txt` file to `main`, where `NNN` is the three-digit experiment number. This is approval to publish. Keep drafts outside that directory. All files in the repository are public.
3. Write the final English text using printable ASCII and line breaks, up to 280 characters including the URL. Put the full URL `https://reliability.kosarevsky.dev/lab/<slug>/` on the last line. Omit mentions and other links. The workflow sets Buffer's AI assistance flag.
4. Check the workflow result and the scheduled time in Buffer. Check Sent after the publication time to confirm delivery.

Only a new approval file triggers automatic scheduling. Edits and deletions leave existing Buffer posts untouched. Make corrections in Buffer. A push adding multiple files stops for individual review.

## Configure once

* In GitHub Actions, restrict the `buffer-x` environment to the `main` branch. Set the environment variables `BUFFER_CHANNEL_ID` and `BUFFER_HANDLE` to the intended X channel's Buffer ID and username.
* Store a dedicated [Buffer API key](https://support.buffer.com/en-us/articles/how-to-create-your-buffer-api-key-ShIgYVwM6j) in the environment secret `BUFFER_API_KEY`. Select only `accountRead`, `postsRead` and `postsWrite`. Replace the key before expiry. Keep it out of files, logs, issue comments and workflow inputs.
* Run **Actions → Buffer X queue → Run workflow** on `main` with `number=check` and **send** unchecked. This only reads the channel, schedule and post history. Compare the scheduled count with Buffer.
* Set the repository variable `BUFFER_DRAFTS_ENABLED` to `true` for automatic drafts. The separate `BUFFER_ENABLED` variable controls scheduling via approval files. Set either variable to `false` to pause that workflow. Manage existing drafts and queued posts in Buffer.

## Troubleshooting

Both jobs check the X channel and schedule. The history scan stops after 20 pages of up to 100 posts. The ten-post Free limit applies when scheduling a post. Draft creation still works when the queue is full.

For a missing draft, check the last scan in Actions and the deployed lab page. Run **Buffer X drafts** on `main` to check again. For an approved file, verify Drafts, the queue and Sent first. Run **Buffer X queue** with the three-digit number and **send** unchecked to test that file. Only if the result is `ready` and the announcement is still missing, start a new run with **send** checked. A timeout can occur after a successful write.

Run the offline tests from the repository root with `python3 -m unittest discover -s social`. Pull requests run these tests without the Buffer secret.
