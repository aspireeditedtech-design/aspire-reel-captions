#!/usr/bin/env python3
"""make_reel.py: script text -> captioned 9:16 reel.

Pipeline: Piper (voiceover) -> Auto-Editor (trim silences) ->
faster-whisper (word timings) -> Remotion CaptionedReel render ->
FFmpeg loudnorm. Artifacts land in output/<slug>/ inside this repo
(or --output-dir / $ASPIRE_REEL_OUTPUT_DIR).

External tools are found on PATH, or via environment variables:
  FFMPEG_BIN, FFPROBE_BIN, PIPER_BIN, AUTO_EDITOR_BIN, PIPER_VOICE
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def tool(env_var: str, default_name: str) -> str:
    """Resolve an external tool from an env var or PATH."""
    return os.environ.get(env_var) or shutil.which(default_name) or default_name


def require_tools(names: dict) -> None:
    missing = [f"{label} ({cmd})" for label, cmd in names.items() if not shutil.which(cmd) and not Path(cmd).exists()]
    if missing:
        print("ERROR: missing external tool(s): " + ", ".join(missing), file=sys.stderr)
        print("Install them (see README) or point the *_BIN env vars at them.", file=sys.stderr)
        raise SystemExit(2)


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:40] or "reel"


def duration(ffprobe: str, path: Path) -> float:
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(out.decode().strip())


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a captioned 9:16 reel from a script.")
    ap.add_argument("--script", help="Voiceover script text")
    ap.add_argument("--script-file", help="Path to a text file with the script")
    ap.add_argument("--hook", required=True, help="Big hook title shown at the top")
    ap.add_argument("--hook-accent", default="", help="Words in the hook to color with the accent")
    ap.add_argument("--keyword", default="GUIDE", help="Comment keyword for the CTA card")
    ap.add_argument("--cta-line", default="and I'll send it to you")
    ap.add_argument("--handle", default=os.environ.get("REEL_HANDLE", "@yourhandle"),
                    help="Handle shown on the reel (default: $REEL_HANDLE or @yourhandle)")
    ap.add_argument("--accent", default="#FACC15", help="Accent color (hex)")
    ap.add_argument("--bg-video", help="Optional background video (preprocessed to 1080x1920)")
    ap.add_argument("--bg-mode", choices=["cover", "blur-fill"], default="cover",
                    help="cover: fill frame (crop); blur-fill: blurred backdrop + contained video")
    ap.add_argument("--bg-start", type=float, default=0.0, help="Start offset (s) into the bg video")
    ap.add_argument("--bg-crop-top", type=float, default=0.0,
                    help="Fraction of height to crop from the top (e.g. 0.14 removes burned-in top text)")
    ap.add_argument("--bg-dim", type=float, default=0.25, help="Dark overlay opacity over bg video")
    ap.add_argument("--voice", default=os.environ.get("PIPER_VOICE", str(REPO_ROOT / "voices" / "en_US-lessac-medium.onnx")),
                    help="Piper voice model (.onnx). Default: $PIPER_VOICE or voices/en_US-lessac-medium.onnx")
    ap.add_argument("--language", default="en", help="Spoken language code for Whisper (default: en)")
    ap.add_argument("--whisper-model", default=os.environ.get("WHISPER_MODEL", "base"),
                    help="faster-whisper model size (default: $WHISPER_MODEL or base)")
    ap.add_argument("--name", help="Output slug (default: from hook)")
    ap.add_argument("--output-dir", default=os.environ.get("ASPIRE_REEL_OUTPUT_DIR", str(REPO_ROOT / "output")),
                    help="Where reel folders are written (default: ./output)")
    ap.add_argument("--out", help="Final MP4 path (default: <output-dir>/<slug>/<slug>.mp4)")
    ap.add_argument("--concurrency", type=int, default=None,
                    help="Remotion render concurrency (default: 1 with bg video, else 2)")
    ap.add_argument("--skip-auto-editor", action="store_true", help="Skip silence trimming")
    args = ap.parse_args()

    script = args.script or (Path(args.script_file).read_text().strip() if args.script_file else None)
    if not script:
        ap.error("pass --script or --script-file")

    ffmpeg = tool("FFMPEG_BIN", "ffmpeg")
    ffprobe = tool("FFPROBE_BIN", "ffprobe")
    piper = tool("PIPER_BIN", "piper")
    auto_editor = tool("AUTO_EDITOR_BIN", "auto-editor")
    require_tools({"ffmpeg": ffmpeg, "ffprobe": ffprobe, "piper": piper, "npx": "npx"})
    if not args.skip_auto_editor:
        require_tools({"auto-editor": auto_editor})
    if not Path(args.voice).exists():
        print(f"ERROR: Piper voice model not found: {args.voice}", file=sys.stderr)
        print("Download one, e.g.:  python -m piper.download_voices en_US-lessac-medium --download-dir voices", file=sys.stderr)
        print("Then pass --voice voices/en_US-lessac-medium.onnx or set PIPER_VOICE.", file=sys.stderr)
        return 2

    slug = slugify(args.name or args.hook)
    work = Path(args.output_dir) / slug
    work.mkdir(parents=True, exist_ok=True)
    (work / "script.txt").write_text(script + "\n")

    # 1) Piper voiceover
    raw_wav = work / "voice-raw.wav"
    run([piper, "-m", args.voice, "-f", str(raw_wav)], input=script.encode())

    # 2) Auto-Editor: trim silences from the voiceover (keeps captions in sync later)
    voice_wav = work / "voice.wav"
    if args.skip_auto_editor:
        shutil.copy(raw_wav, voice_wav)
    else:
        run([auto_editor, str(raw_wav), "--output", str(voice_wav), "--margin", "0.2s", "--no-open"])
    print(f"voice: {duration(ffprobe, raw_wav):.2f}s raw -> {duration(ffprobe, voice_wav):.2f}s trimmed")

    # 3) faster-whisper word timings -> Remotion Caption[]
    from faster_whisper import WhisperModel

    try:
        model = WhisperModel(args.whisper_model, device="cpu", compute_type="int8", local_files_only=True)
    except Exception:
        model = WhisperModel(args.whisper_model, device="cpu", compute_type="int8")
    # Decode with FFmpeg to raw float32 16kHz mono (avoids PyAV decoder issues)
    import numpy as np

    raw = subprocess.check_output(
        [ffmpeg, "-v", "error", "-i", str(voice_wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    )
    audio = np.frombuffer(raw, dtype=np.float32)
    segments, _info = model.transcribe(audio, language=args.language, word_timestamps=True)
    captions = []
    for seg in segments:
        for w in seg.words or []:
            word = w.word.strip()
            if not word:
                continue
            text = word if not captions else f" {word}"
            cap = {
                "text": text,
                "startMs": int(w.start * 1000),
                "endMs": int(w.end * 1000),
                "timestampMs": int(((w.start + w.end) / 2) * 1000),
                "confidence": round(float(w.probability), 3) if w.probability is not None else None,
            }
            if word.endswith((".", "!", "?")):
                cap["pageBreakAfter"] = True
            captions.append(cap)
    if not captions:
        print("ERROR: whisper produced no words", file=sys.stderr)
        return 1
    (work / "captions.json").write_text(json.dumps(captions, indent=2))
    print(f"captions: {len(captions)} words, last ends {captions[-1]['endMs'] / 1000:.2f}s")

    # CTA card appears when the script says "comment"
    cta_start_ms = next(
        (c["startMs"] for c in captions if c["text"].strip().lower().strip(".,!?") == "comment"),
        max(0, captions[-1]["endMs"] - 3200),
    )

    # 4) Stage assets into the Remotion public/ folder
    public = REPO_ROOT / "public"
    public.mkdir(parents=True, exist_ok=True)
    audio_name = f"{slug}-audio.wav"
    shutil.copy(voice_wav, public / audio_name)
    bg_name = None
    if args.bg_video:
        # Preprocess: trim/loop to reel length, optional top crop, fit to 1080x1920, strip audio
        need = duration(ffprobe, voice_wav) + 2.2
        processed = work / "bg-processed.mp4"
        crop_top = f"crop=iw:ih*(1-{args.bg_crop_top}):0:ih*{args.bg_crop_top}," if args.bg_crop_top > 0 else ""
        if args.bg_mode == "cover":
            vf = (f"{crop_top}scale=1080:1920:force_original_aspect_ratio=increase,"
                  f"crop=1080:1920,unsharp=5:5:0.6,fps=30")
        else:
            vf = (f"{crop_top}split[a][b];"
                  f"[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=40[bg];"
                  f"[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30")
        run([ffmpeg, "-y", "-v", "error", "-stream_loop", "-1",
             "-i", args.bg_video, "-ss", str(args.bg_start), "-t", f"{need:.2f}", "-vf", vf, "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(processed)])
        bg_name = f"{slug}-bg.mp4"
        shutil.copy(processed, public / bg_name)
        print(f"bg: {args.bg_video} -> {processed} ({need:.1f}s, {args.bg_mode})")

    props = {
        "hook": args.hook,
        "hookAccent": args.hook_accent,
        "keyword": args.keyword,
        "ctaLine": args.cta_line,
        "handle": args.handle,
        "accent": args.accent,
        "captions": captions,
        "audioSrc": audio_name,
        "bgVideo": bg_name,
        "bgDim": args.bg_dim,
        "ctaStartMs": cta_start_ms,
    }
    props_path = work / "props.json"
    props_path.write_text(json.dumps(props, indent=2))

    # 5) Remotion render
    render_out = work / "render.mp4"
    concurrency = args.concurrency if args.concurrency else (1 if bg_name else 2)
    run(
        ["npx", "remotion", "render", "src/index.ts", "CaptionedReel", str(render_out),
         f"--props={props_path}", f"--concurrency={concurrency}", "--timeout=120000"],
        cwd=REPO_ROOT,
    )

    # 6) Loudnorm for social platforms
    final = Path(args.out) if args.out else work / f"{slug}.mp4"
    final.parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg, "-y", "-v", "error", "-i", str(render_out),
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(final)])
    print(f"FINAL: {final} ({duration(ffprobe, final):.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
