# Modular Video Workflow

**A vertical video editing project your coding agent runs.**

Turn long recordings into short vertical videos with an editing assistant, ffmpeg, and HyperFrames. Review the rough cut, storyboard, edit, and sound before exporting.

This is an editing workflow, not a one-command video generator. The browser review tools run locally and do not require an AI account. You can use Claude Code, Codex, or another assistant that can read project files and run local commands.

## Quick start

1. Clone the repository and open its folder in your terminal:

   ```sh
   git clone https://github.com/leewaterman/modular-video-workflow.git
   cd modular-video-workflow
   ```

2. Run `claude` for Claude Code, `codex` for Codex, or launch another coding agent with file and shell access.
3. Put your recording and any transcript in [`raw/`](raw/README.md), then paste the [starter prompt](docs/usage.md#starter-prompt) into your agent.

## Try the review pages

Clone the repository and open a shell in its root. With Node.js 22.19+ and ffmpeg on your PATH, run:

```sh
ffmpeg -hide_banner -loglevel error \
  -f lavfi -i testsrc2=size=640x360:rate=24 \
  -f lavfi -i "aevalsrc=0.2*sin(2*PI*440*t)*(0.5+0.5*sin(2*PI*t)):s=48000" \
  -t 20 -c:v libx264 -pix_fmt yuv420p -c:a aac -movflags +faststart \
  samples/sample.mp4
npm run review
```

Open [the local review page](http://127.0.0.1:4173/). The command creates a 20-second clip with moving test bars and a quiet test tone; the repository includes its beat timings, not the MP4.

- **Rough cut:** seek on the waveform, trim or split a segment, undo, and approve the kept ranges.
- **Storyboard:** inspect stills and timing, then approve the visual plan.
- **Beat player:** jump to a beat, leave a note at an exact second, and approve the edit or sound preview.

## Full usage guide

Start with the [usage guide](docs/usage.md) for setup, a starter prompt, and the six-step edit. [AGENTS.md](AGENTS.md) is the shared entry point for editing assistants; [CLAUDE.md](CLAUDE.md) is the Claude Code entry point.

The example scripts and templates are references. Adapt the source paths, placeholder branding, cutaways, and audio for your footage.

## License and media

The original project files are available under the [MIT License](LICENSE). Dependencies and materials you bring keep their own terms. No original footage, music, logos, or finished edits are included.
