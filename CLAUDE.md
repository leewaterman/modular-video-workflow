@AGENTS.md

# claude-edit: video editing workflow

Turn long raw recordings (sermons) into short vertical videos with Claude, ffmpeg and HyperFrames. Six steps, with a review stop after four of them.

## Rules

1. `raw/` is read-only. Never write, move, rename or re-encode anything in `raw/`. Read it, derive from it into `working/`.
2. Every beat renders as its own clip (`working/beats/<id>.mp4`). Never render the whole video in one pass until the final step.
3. After each beat renders, spawn a fresh subagent that looks at frames of that clip (first, middle, last, and every caption change) and reports overlaps, clipping, wrong words and spacing faults. Fix what it finds, re-render, check again.
4. Sound effects come only from a set you have listened to (`uv run earshot describe`, `earshot sheet`, `earshot critique`). At most about 8 effects per 30 s. Voice always wins: effects sit 18-26 LU under the voice and never cover a word.
5. Media (`raw/`, `b-roll/`, `delivered/`, `references/`, `working/`) never enters git.
6. Do not touch the global Claude Code settings or the nix-darwin config. Everything is installed inside this folder.
7. Dead air between words is capped at 0.30 s.

## Layout

- `raw/` source recordings and transcripts (read-only). `b-roll/` stock cutaways. `references/` style references. `working/` all renders, transcripts, review state. `delivered/` final files.
- `review/` review pages (see below). `samples/` a short sample clip and sample beats for trying the pages.

## The six steps

### 1. Setup
Set up the tools with `docs/usage.md`. For a new video: put the raw file and transcript in `raw/`, the style reference and logos in `references/`, then word-time the transcript.
Prompt: "Read raw/<video>.txt and transcribe raw/<video>.mp4 with faster-whisper (large-v3-turbo, word timestamps) into working/words.json. Do not modify anything in raw/."

### 2. Rough cut  (review stop 1)
Prompt: "Using working/words.json, pick the main points of the sermon that will catch attention in a <length> vertical Short. Write a cut list of pieces (start-end, words), tightened so dead air between words is at most 0.30 s, with a hook first. Render a rough cut to working/rough.mp4 and write working/rough-cut-input.json."
Review: `npm run review`, open the rough-cut player. Trim, split, undo, approve. Approval is saved to `working/review/rough-cut.json`; apply it to the cut list.

### 3. Storyboard  (review stop 2, alongside the rough cut)
Prompt: "From the approved rough cut, divide the Short into beats. For each beat write working/beats.json: id, start, end, words, and what is on screen (speaker, b-roll, graphic, caption style). Extract one still per beat."
Review: storyboard page (stills per beat with timing and words). Approve.

### 4. Edit with notes  (review stop 3)
Prompt: "Build each beat as its own HyperFrames composition (use the hyperframes skills and the style reference in references/): top block, one-word captions in heavy caps with gold-glow key words, watermark, handles in the last 5 s. Render each beat to working/beats/<id>.mp4, then a fresh subagent checks rendered frames per rule 3. Join the beats into working/edit.mp4."
Review: beat player (whole video, beat timeline, notes at an exact second). Notes are saved to `working/review/beats.json`. Prompt for the next round: "Apply the notes in working/review/beats.json, re-render only the beats they touch."
When approved, save the look as a HyperFrames template for later videos.

### 5. Sound  (review stop 4)
Prompt: "Add a music bed under the voice (licence-safe source only) and sound effects from earshot at cuts and key words. Listen to every effect first, keep to rule 4, mix to working/mixed.mp4."
Review: beat player again, with notes.

### 6. Final render
Prompt: "Render the approved edit at full quality to delivered/<name>.mp4 (H.264, vertical 1080x1920, loudness about -14 LUFS). Verify duration, size and loudness with ffprobe/ffmpeg."

## Commands

- Python: `uv run <cmd>` (faster-whisper, earshot). Node: `npx hyperframes ...`, `npx playwright ...`.
- Review pages: `npm run review` then open http://127.0.0.1:4173/ . Pages take `?video=<path>` and `?beats=<path>` inside this folder.
- Sound effects: write WAV (`-o x.wav`); this ffmpeg has no libvorbis, so `.ogg` fails.
- faster-whisper 1.2.1 needs `av==16.0.1` (pinned in `pyproject.toml`).
