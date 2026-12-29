# Editing workflow

Read [the usage guide](docs/usage.md) before you edit. It describes the six steps, the four approvals, and the files each review page writes.

Treat `raw/` as read-only. Keep transcripts, media, intermediate renders, and review state out of Git. Work from the project root and keep the review server on loopback.

Stop for rough-cut, storyboard, picture, and sound approval. At each stop, reuse this checkout’s review server or run `npm run review` from the project root in the background and wait for it to respond on loopback. Open the exact [review URL](docs/usage.md#open-the-right-review-page) with the current `video` and, where used, `beats` paths. Use `open "$url"` on macOS or `xdg-open "$url"` where available. If the browser cannot open, give the editor the exact URL.

Tell the editor what to review and how to select **Approve**. Wait for a fresh `approved: true` in that page’s saved JSON for this round, then apply the saved decision before continuing. A notes-only save or an earlier approval does not count.

Render one clip per beat until assembly, and have a separate reviewer check the first, middle, and last frames and each caption change.

Use only media the editor has the rights to use. Keep speech clear, and verify the exported file before sharing it.

## Media sources

- **Music:** Use only tracks from [Mixkit's free stock music library](https://mixkit.co/free-stock-music/) covered by the [Mixkit Stock Music Free License](https://mixkit.co/license/modal/musicFree/). Keep candidates in `working/music/cand/`, rank them against the Short's mood with `uv run earshot rank "<mood>" working/music/cand/`, and log the pick in `working/music/README.txt`.
- **Sound effects:** Generate WAVs locally from text prompts with `uv run earshot make "a soft whoosh" -o working/sfx/whoosh.wav`. Use the default offline generation without a model; do not download effects. Keep them in `working/sfx/` and record the effects to use for each Short in `working/shorts/<short>/mix.json`.
- **B-roll:** Use Pexels videos and Mixkit clips licensed for commercial use. Map topics to clip IDs in `tools/stock.json`; `tools/beats.py` picks topics from beat keywords and looks up the clips. For `p` IDs, keep Pexels photos in `b-roll/` and turn them into slow push-ins. For `m` IDs, keep Mixkit videos in `b-roll/`. Make `ref-` clips as slow pans from a still you can use in `references/` or from a public-domain photo. Put the ready-to-use MP4s in `working/stock/clips/<id>.mp4` for `tools/prep.py`.
