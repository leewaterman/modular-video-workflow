# Edit your first vertical video

Open the project in your coding agent using the [Quick start](../README.md#quick-start). Use this guide with a recording you have permission to edit. Try the [20-second review demo](../README.md#try-the-review-pages) to learn the controls.

## Set up the editing tools

The setup path below is for macOS. Other platforms are unverified for the full editing workflow. Install Git and Node.js 22.19+ first. With Homebrew, run these commands from the project root:

```sh
brew install ffmpeg uv
uv sync --locked
npm ci
npx playwright install chromium
```

The lockfile pins Python dependencies, including PyAV 16.0.1 for faster-whisper. The project uses Python 3.12. Allow for the first Whisper model download; use a small model to check audio and timestamps before transcribing a long recording. Use WAV for Earshot effects.

The review demo does not need Python, npm packages, or an editing assistant. Get optional HyperFrames skills from [upstream](https://github.com/heygen-com/hyperframes) if your assistant uses them.

## Bring your own recording

Put the recording and any existing transcript in the included [`raw/` folder](../raw/README.md). Git ignores everything placed there except its README. Put style references and licensed graphics in `references/`, and optional cutaways in `b-roll/`.

Treat `raw/` as read-only. Write transcripts, cuts, renders, and review state to `working/`. Put the final export in `delivered/`. Keep private media and credentials out of Git.

Start an assistant from the project root. Open `claude` for Claude Code, `codex` for Codex, or use another assistant with shell and file access. If it does not read `AGENTS.md`, ask it to read that file first. You can run the same local tools yourself.

Only share transcripts, images, or media with an AI service when you have permission to do so. A local review server does not make the assistant offline.

### Starter prompt

> Read AGENTS.md and this usage guide. My recording is in raw/. Make a 45-second vertical Short with a hook in the first line. Check the audio, then write a word-timed transcript to working/words.json. Keep raw/ untouched. At each approval stop, starting with the rough cut in step 2, run `npm run review` in the background if needed and open the exact review URL in my browser with the current video path and beat map where needed. Tell me what to review and wait for the saved approval JSON before continuing.

## Work through six steps

The first approval is the rough cut in step 2. For steps 2 through 5, the assistant follows [Open the right review page](#open-the-right-review-page) before continuing.

1. **Check and transcribe.** Use ffprobe to confirm the recording has an audio track. Use faster-whisper with word timestamps and check important names against the supplied transcript or the audio.
2. **Make a rough cut.** Pick a hook and keep only the passages that support it. Tighten dead air between words to at most 0.30 seconds without clipping speech. Save a playable cut, for example `working/rough.mp4`. Open the rough-cut player and ask the editor to trim or split as needed, then select **Approve**. Apply the approved ranges to the cut list.
3. **Storyboard the approved cut.** Break the cut into beats and choose a speaker shot, cutaway, or graphic for each. Give each review row an `id`, `start`, `end`, and `words`, with times in seconds on the cut timeline. Save the rows to `working/storyboard.json`, open the storyboard, and ask the editor to check the stills, timing, and words before selecting **Approve**.
4. **Render and review the edit.** Make one HyperFrames composition and one clip per beat. Use a separate reviewer to check the first, middle, and last frames and every caption change for clipping, overlaps, spacing, and wrong words. Join the checked beats into `working/edit.mp4` and create a beat map for that exact video, such as `working/edit-beats.json`. Open the beat player for the edit and ask the editor to check the picture, leave timecoded notes as needed, then select **Approve** when ready. Apply notes and re-render only affected beats.
5. **Mix and review sound.** Choose a music bed and generate effects using the [media sourcing rules](../AGENTS.md#media-sources). Listen to every effect before placing it. Keep effects 18 to 26 LU below the voice, use at most about eight per 30 seconds, and never cover a word. Open `working/mixed.mp4` in the beat player, reusing the edit’s beat map if picture timing did not change. Ask the editor to listen, leave timecoded notes as needed, then select **Approve** when ready.
6. **Export the approved cut.** Deliver a 1080 × 1920 H.264 MP4 with AAC audio in `delivered/`. Aim for -14 LUFS integrated and check the final duration, codecs, loudness, and true peak with ffprobe and ffmpeg. Play the exported file before sharing it.

## Adapt the example scripts

The rough-cut, tracking, layer prep, and assembly scripts read `raw/source.mp4` by default. To use an existing recording without renaming it, set `VIDEO_SOURCE` to its path and pass that same path to `tools/cutlist.py`.

The cut-list script uses the supplied piece order for `main`. Pass a piece ID after the output directory to make an additional `open-<piece-id>` version with that piece first. The assembly script uses all versions in the cut list unless you name specific versions.

Edit the topic words in `tools/beats.py` and the caption highlights in `tools/hfbeat.py` to suit your transcript. Replace the placeholder clip IDs in `tools/stock.json` and prepare the corresponding MP4s using the [media sourcing rules](../AGENTS.md#media-sources).

Pass the chosen music file to `tools/mix.py`. The example script does not read a Short's `mix.json`; adapt its example effect placements to match that plan. Replace the example voice loudness with a measurement from your edit.

## Open the right review page

At each approval stop, the assistant runs `npm run review` from the project root in the background unless the review server for this checkout is already running. Once it responds, the assistant opens the full URL for that stop in the editor’s browser with `open "$url"` on macOS or `xdg-open "$url"` where available. It uses the actual project-relative paths in the query, URL-encoded as needed. If the browser cannot open, the assistant gives the editor the full URL.

| Review | Local URL | Saved state |
| --- | --- | --- |
| Rough cut | `http://127.0.0.1:4173/page/rough-cut.html?video=working/rough.mp4` | `working/review/rough-cut.json` |
| Storyboard | `http://127.0.0.1:4173/page/storyboard.html?video=working/rough.mp4&beats=working/storyboard.json` | `working/review/storyboard.json` |
| Edit | `http://127.0.0.1:4173/page/beats.html?video=working/edit.mp4&beats=working/edit-beats.json` | `working/review/beats.json` |
| Sound | `http://127.0.0.1:4173/page/beats.html?video=working/mixed.mp4&beats=working/edit-beats.json` | `working/review/beats.json` |

The assistant tells the editor what to review, then waits for a fresh `approved: true` in the saved JSON for that round before applying the decision and continuing. Saving notes is not approval. The pages do not change video files. Edit and sound share one notes file, so the edit approval does not approve the sound mix. Keep the edit notes before saving sound notes if you need both.

If the sample will not play, generate `samples/sample.mp4` first. If your own video plays but its beat timeline is empty, check the beat map path and confirm every row has numeric `start` and `end` times. Use the server only on loopback with project files you trust; it is not a hosted review service.
