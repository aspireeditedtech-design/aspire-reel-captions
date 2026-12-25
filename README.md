# aspire-reel-captions

Turn a script — plus optional background footage — into a finished **9:16 captioned reel** with karaoke word highlighting, a big hook title, and a comment-keyword CTA card. One command, fully local, no API keys.

Built by [Md Irfan Raza](https://www.instagram.com/edit_aspire) (Aspire Edit and Marketing, Jharia/Dhanbad) for video editors and creators who post talking-head style reels every day and are tired of hand-timing captions.

## Demo

| Hook + captions | Mid-reel | Comment-keyword CTA |
| --- | --- | --- |
| ![Hook and karaoke captions](docs/demo-frame-1.jpg) | ![Captions mid-reel](docs/demo-frame-7.jpg) | ![CTA card](docs/demo-frame-15.jpg) |

Frames from the sample in [`examples/`](examples/) ("Your first 3 seconds are killing your reel", keyword `HOOK`).

## What you get

- **Karaoke captions** — every spoken word highlights in your accent color as it is said, TikTok-style paging, big Archivo Black type with outline.
- **Hook title** — animated word-by-word at the top, with accent words colored.
- **Comment-keyword CTA card** — pops in automatically when your script says the word "comment" (e.g. *"Comment HOOK and I'll send you the template"*).
- **Optional background footage** — your clip behind the captions, with dim overlay, top/bottom scrims and a slow zoom. Landscape footage can use a blurred backdrop.
- **Progress bar + your handle** on every frame.
- **Loudness normalized** audio (-14 LUFS) ready for Instagram/YouTube/TikTok.

## How it works

```
script text
  -> Piper TTS            (local voiceover)
  -> Auto-Editor          (trims silences/dead air)
  -> faster-whisper       (word-level timings)
  -> Remotion             (1080x1920 CaptionedReel render)
  -> FFmpeg loudnorm      (final MP4)
```

Everything runs on your machine. No cloud, no per-video cost.

## Requirements

- **Node.js 20+** (Remotion 4)
- **Python 3.10+**
- **FFmpeg + ffprobe** on your PATH
- Python packages: `piper-tts`, `auto-editor`, `faster-whisper`, `numpy` (see `requirements.txt`)
- A **Piper voice model** (`.onnx`, downloaded separately — see below)

> **Remotion licence note:** this project's own code is MIT, but Remotion itself has its own licence. Remotion is free for individuals and small teams; larger/commercial teams need a Remotion licence. Check the current terms before commercial use: https://www.remotion.dev/docs/license

## Install

```sh
git clone https://github.com/aspireeditedtech-design/aspire-reel-captions.git
cd aspire-reel-captions

# Node side (Remotion template)
npm install

# Python side (pipeline)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# A Piper voice (one-time download, ~60 MB)
python -m piper.download_voices en_US-lessac-medium --download-dir voices
```

## Quickstart

```sh
python scripts/make_reel.py \
  --script "Your reel isn't boring. Your first three seconds are. Open on the result, then explain how you did it. Comment HOOK and I'll send you my exact opening template." \
  --hook "Your first 3 seconds are killing your reel" \
  --hook-accent "3 seconds" \
  --keyword HOOK \
  --cta-line "and I'll send you my exact opening template" \
  --handle "@yourhandle" \
  --name my-first-reel
```

Output: `output/my-first-reel/my-first-reel.mp4`, plus the intermediates (`script.txt`, `voice.wav`, `captions.json`, `props.json`) in the same folder so you can inspect or re-render.

With background footage behind the captions:

```sh
python scripts/make_reel.py \
  --script-file examples/script.txt \
  --hook "Your first 3 seconds are killing your reel" \
  --hook-accent "3 seconds" --keyword HOOK \
  --handle "@yourhandle" --name bg-demo \
  --bg-video footage.mp4 --bg-mode cover --bg-start 4 --bg-dim 0.25
```

Preview/edit the template visually in Remotion Studio:

```sh
npm run dev
```

## Options

| Option | Default | What it does |
| --- | --- | --- |
| `--script` | — | Voiceover script text (or use `--script-file`) |
| `--script-file` | — | Path to a text file with the script |
| `--hook` | required | Big hook title at the top |
| `--hook-accent` | `""` | Hook words to color with the accent |
| `--keyword` | `GUIDE` | Comment keyword on the CTA card |
| `--cta-line` | `and I'll send it to you` | Line under the keyword |
| `--handle` | `$REEL_HANDLE` or `@yourhandle` | Handle shown top-right |
| `--accent` | `#FACC15` | Accent color (hex) |
| `--bg-video` | — | Background footage (preprocessed to 1080x1920) |
| `--bg-mode` | `cover` | `cover` fills the frame; `blur-fill` keeps the whole video over a blurred backdrop |
| `--bg-start` | `0` | Start offset (seconds) into the bg video; it loops if shorter than the reel |
| `--bg-crop-top` | `0` | Fraction of height to crop from the top (e.g. `0.14` removes burned-in top text) |
| `--bg-dim` | `0.25` | Dark overlay opacity over the bg video |
| `--voice` | `$PIPER_VOICE` or `voices/en_US-lessac-medium.onnx` | Piper voice model |
| `--language` | `en` | Spoken language code for Whisper |
| `--whisper-model` | `$WHISPER_MODEL` or `base` | faster-whisper model size |
| `--name` | from hook | Output slug |
| `--output-dir` | `$ASPIRE_REEL_OUTPUT_DIR` or `./output` | Where reel folders are written |
| `--out` | `<output-dir>/<slug>/<slug>.mp4` | Final MP4 path |
| `--concurrency` | 1 with bg video, else 2 | Remotion render concurrency |
| `--skip-auto-editor` | off | Skip silence trimming |

External tools are found on `PATH`, or via `FFMPEG_BIN`, `FFPROBE_BIN`, `PIPER_BIN`, `AUTO_EDITOR_BIN`.

## Tips

- Say the word **"comment"** in your script where you want the CTA card to appear.
- Short sentences caption better. End sentences with `.` `!` `?` to force a caption page break.
- `--bg-crop-top` is handy when reusing an already-published reel as background footage.
- Rendering is CPU work: a 20-second reel takes a few minutes on a normal laptop. Lower `--concurrency` if your machine runs out of memory.

## Roadmap

- [ ] Bring-your-own-voiceover mode (skip Piper, caption an existing recording)
- [ ] More caption styles (boxed, minimal, two-line)
- [ ] Hindi/Hinglish voice + caption presets
- [ ] Batch mode: a folder of scripts -> a week of reels
- [ ] 1:1 and 16:9 exports

Ideas and pull requests welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing

Students, editors and creators: issues and PRs are welcome. Keep changes small, describe what you changed, and test a render before submitting. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT — see [LICENSE](LICENSE). The bundled Archivo Black font is under the SIL Open Font License 1.1 (see `public/fonts/README.md`). Remotion has its own licence terms (see the note under Requirements).

---

Maintained by **Md Irfan Raza** — Aspire Edit and Marketing, Jharia, Dhanbad. If this saved you captioning time, a star helps other editors find it.
