# Short look: pop captions over a full-frame speaker

An approved vertical Short look, reusable for later videos. The build is in four scripts.

| Step | Command |
| --- | --- |
| Speaker layers, voice track, caption timing | `VIDEO_SOURCE=raw/<video>.mp4 uv run tools/shortprep.py working/storyboard.json working/rough/cutlists.json working/hf` |
| One HyperFrames composition per beat | `uv run tools/shortbeat.py working/hf` |
| Render a beat | `cd working/hf && HYPERFRAMES_NO_TELEMETRY=1 npx hyperframes render -c <id>.html -o ../beats/<id>.mp4 -f 30000/1001 -q delivery --quiet` |
| Frames for the per-beat reviewer | `uv run tools/reviewframes.py working/hf/timing.json working/beats working/review-frames` |
| Join the beats and voice | `uv run tools/shortjoin.py working/hf working/beats working/edit.mp4 working/edit-beats.json` |

Storyboard stills in the same look: `uv run tools/stills.py working/storyboard.json working/rough.mp4 working/stills`.

## Storyboard fields the look reads

- `shot.crop`: `[x, y, w, h]` in source pixels, 9:16. The speaker fills the frame.
- `captions`: chunks of 1-2 words, `{"text", "key", "color"}`. `key` is the one word drawn in `cyan` or `red`. `"all": true` colours the whole chunk, for numbers. A chunk under 0.18 s on screen joins the next chunk.
- `title`: `{"lines": [...]}`. A white rounded box over the chest, on screen from the first frame, with no word captions in that beat.
- `tag`: `{"text": "Lamentations 3:21-23", "in": true}`. A small white label just above the captions, such as a scripture reference. Put it on every beat it should cover; set `"in": true` only on the first, so it pops in once and holds across the beat joins.
- `graphic`: `{"kind": "arrow", "from", "to"}`. A full-screen navy card with a small grey "from", a gold arrow, and a glowing "to". Captions keep running over it.

## Style

- Captions use Luckiest Guy at 112 px, shrunk to fit 980 px. They are white with a round 12 px black outline and a soft drop shadow, centred at y = 1560 of 1920.
- Key colours: cyan `#02E7F4`, red `#FC013D`. Use about one key word every 2-4 s.
- Each chunk pops in: scale 0.85 -> 1 over 0.14 s with `back.out(3)`. There is no exit animation.
- The title card uses Montserrat Black at 70 px, black on a white 22 px-radius box.
- Fonts are in `template/fonts`: Luckiest Guy under Apache 2.0 and Montserrat under OFL, with their licence files.

The look was first matched to a reference Short the editor chose. The analysis is in `references/caption-style.md`, which is not in git.
