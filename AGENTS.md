# Editing workflow

Read [the usage guide](docs/usage.md) before you edit. It describes the six steps, the four approvals, and the files each review page writes.

Treat `raw/` as read-only. Keep transcripts, media, intermediate renders, and review state out of Git. Work from the project root and keep the review server on loopback.

Stop for rough-cut, storyboard, picture, and sound approval. At each stop, reuse this checkout’s review server or run `npm run review` from the project root in the background and wait for it to respond on loopback. Open the exact [review URL](docs/usage.md#open-the-right-review-page) with the current `video` and, where used, `beats` paths. Use `open "$url"` on macOS or `xdg-open "$url"` where available. If the browser cannot open, give the editor the exact URL.

Tell the editor what to review and how to select **Approve**. Wait for a fresh `approved: true` in that page’s saved JSON for this round, then apply the saved decision before continuing. A notes-only save or an earlier approval does not count.

Render one clip per beat until assembly, and have a separate reviewer check the first, middle, and last frames and each caption change.

Use only media the editor has the rights to use. Keep speech clear, and verify the exported file before sharing it.
