# Example

`script.txt` is the sample script from the README demo frames.

Run it:

```sh
python scripts/make_reel.py \
  --script-file examples/script.txt \
  --hook "Your first 3 seconds are killing your reel" \
  --hook-accent "3 seconds" \
  --keyword HOOK \
  --cta-line "and I'll send you my exact opening template" \
  --handle "@yourhandle" \
  --name demo-first-3-seconds
```

`props.example.json` shows the shape of the props file the pipeline generates
for Remotion (captions trimmed to the first few words). You normally never
write this by hand — `make_reel.py` creates the real one in `output/<slug>/`.
