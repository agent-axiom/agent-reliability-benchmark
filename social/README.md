# Announcing a benchmark result on X

The Buffer X queue workflow can add a reviewed experiment announcement to the channel's next available slot. Buffer handles delivery on Tuesdays and Thursdays at 19:00 in Europe/Moscow. Existing Buffer posts stay in place.

## Approve an announcement

1. Publish the experiment's lab page. Check the numbers, limitations and link in the proposed text. The workflow checks the page identity only.
2. Add one new `social/approved/NNN.txt` file to `main`, where `NNN` is the three-digit experiment number. This is approval to publish. Keep drafts outside that directory. All files in the repository are public.
3. Write the final English text using printable ASCII and line breaks, up to 280 characters including the URL. Put the full URL `https://reliability.kosarevsky.dev/lab/<slug>/` on the last line. Omit mentions and other links. The workflow sets Buffer's AI assistance flag.
4. Check the workflow result and the scheduled time in Buffer. Check Sent after the publication time to confirm delivery.

Only a new file triggers automatic scheduling. Edits and deletions leave existing Buffer posts untouched. Make corrections in Buffer. A push adding multiple files stops for individual review. The workflow does not generate copy, replay old results or create recurring posts when there is no new material.

## Configure once

* In GitHub Actions, restrict the `buffer-x` environment to the `main` branch. Set the environment variables `BUFFER_CHANNEL_ID` and `BUFFER_HANDLE` to the intended X channel's Buffer ID and username.
* Store a dedicated [Buffer API key](https://support.buffer.com/en-us/articles/how-to-create-your-buffer-api-key-ShIgYVwM6j) in the environment secret `BUFFER_API_KEY`. Select only `accountRead`, `postsRead` and `postsWrite`. Replace the key before expiry. Keep it out of files, logs, issue comments and workflow inputs.
* Run **Actions → Buffer X queue → Run workflow** on `main` with `number=check` and **send** unchecked. This only reads the channel, schedule and post history. Compare the scheduled count with Buffer.
* To enable live additions, set the repository Actions variable `BUFFER_ENABLED` to `true`. Set it to `false` to stop new additions. Posts already queued are managed separately in Buffer.

## Troubleshooting

The job checks the X channel and its schedule, the experiment number in the lab title and badge, the ten-post queue limit and the history visible to the API. A matching lab URL or text skips a duplicate. A matching draft, approval request or failed post must be resolved in Buffer first. The scan stops after 20 pages of up to 100 posts.

For a missed addition, verify the queue and Sent first. Start a new manual run with the three-digit number and **send** unchecked to test the approved file. Only if the result is `ready` and the announcement is still missing, start a new run with **send** checked. A timeout can occur after a successful write. There are no automatic write retries. Re-running the same Actions run cannot send again.

Run the offline tests from the repository root with `python3 -m unittest discover -s social`. Pull requests run these tests without the Buffer secret.
