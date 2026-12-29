@AGENTS.md

# Modular Video Workflow in Claude Code

Turn long recordings into short vertical videos with Claude Code, FFmpeg, and HyperFrames. Six steps, with a review stop after four of them.

## Rules

1. `raw/` is read-only. Never write, move, rename or re-encode anything in `raw/`. Read it, derive from it into `working/`.
2. Every beat renders as its own clip (`working/beats/<id>.mp4`). Never render the whole video in one pass until the final step.
3. After each beat renders, spawn a fresh subagent that looks at frames of that clip (first, middle, last, and every caption change) and reports overlaps, clipping, wrong words and spacing faults. Fix what it finds, re-render, check again.
4. Sound effects come only from a set you have listened to (`uv run earshot describe`, `earshot sheet`, `earshot critique`). At most about 8 effects per 30 s. Voice always wins: effects sit 18-26 LU under the voice and never cover a word.
5. Media and transcripts (`raw/`, `b-roll/`, `delivered/`, `references/`, `working/`) never enter git.
6. Keep project settings in this folder. Do not change global Claude Code or system settings.
7. Dead air between words is capped at 0.30 s.

## Layout

- `raw/` source recordings and transcripts (read-only). `b-roll/` stock cutaways. `references/` style references. `working/` all renders, transcripts, review state. `delivered/` final files.
- `review/` review pages (see below). `samples/` a short sample clip and sample beats for trying the pages.

## The six steps

At each review stop, follow `AGENTS.md`: start or reuse the background review server, open the exact URL from the [review table](docs/usage.md#open-the-right-review-page), explain what to review, and wait for fresh approval JSON.

### 1. Setup
Set up the tools with `docs/usage.md`. For a new video: put the recording and any existing transcript in `raw/`, and any style references or graphics in `references/`.
Prompt: "Transcribe raw/<video>.mp4 with faster-whisper (large-v3-turbo, word timestamps) into working/words.json. Use any supplied transcript to check names. Do not modify anything in raw/."

### 2. Rough cut (review stop 1)
Prompt: "Use working/words.json to pick a hook and the passages that support it for a <length> vertical Short. Write a cut list of pieces (start-end, words), tightened so dead air between words is at most 0.30 s. Render a rough cut to working/rough.mp4 and write working/rough-cut-input.json."
Review: open the rough-cut player and ask the editor to trim or split as needed, then select **Approve**. Apply the ranges from `working/review/rough-cut.json` to the cut list.

### 3. Storyboard (review stop 2)
Prompt: "Divide the approved rough cut into beats. Write id, start, end, words, and what is on screen (speaker, b-roll, graphic, caption style) for each beat in working/storyboard.json. Extract one still per beat."
Review: open the storyboard and ask the editor to check the stills, timing, and words, then select **Approve**.

### 4. Edit with notes (review stop 3)
Prompt: "Build each beat as its own composition using the HyperFrames skills. Use the supplied style reference for framing, captions, and any branding. Render each beat to working/beats/<id>.mp4, then have a fresh subagent check rendered frames per rule 3. Join the beats into working/edit.mp4 and write working/edit-beats.json for its timeline."
Review: open the beat player for the edit. Ask the editor to check the picture, leave timecoded notes as needed, then select **Approve** when ready. For another round, apply the notes from `working/review/beats.json` and re-render only affected beats.
When approved, save the look as a HyperFrames template for later videos.

### 5. Sound (review stop 4)
Prompt: "Follow the media sources in AGENTS.md to choose music and generate sound effects. Listen to every effect first, keep to rule 4, and mix to working/mixed.mp4."
Review: open the beat player for the mix. Ask the editor to listen, leave timecoded notes as needed, then select **Approve** when ready.

### 6. Final render
Prompt: "Render the approved edit at full quality to delivered/<name>.mp4 (H.264, vertical 1080x1920, loudness about -14 LUFS). Verify duration, size and loudness with ffprobe/ffmpeg."

## Commands

- Python: `uv run <cmd>` (faster-whisper, earshot). Node: `npx hyperframes ...`, `npx playwright ...`.
- Review pages: see [Open the right review page](docs/usage.md#open-the-right-review-page) for URLs and saved state.
- Sound effects: write WAV (`-o x.wav`); this ffmpeg has no libvorbis, so `.ogg` fails.
- faster-whisper 1.2.1 needs `av==16.0.1` (pinned in `pyproject.toml`).
