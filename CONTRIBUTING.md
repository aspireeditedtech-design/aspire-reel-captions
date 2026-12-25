# Contributing

Thanks for helping make captioned reels easier for editors and creators.

## Ways to contribute

- **Report a bug** — open an issue with your OS, Node/Python versions, the exact
  command you ran, and the error output.
- **Suggest a feature** — open an issue describing the reel you are trying to
  make and what is missing.
- **Send a pull request** — caption styles, language presets, docs fixes and
  pipeline improvements are all welcome.

## Development setup

```sh
npm install
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m piper.download_voices en_US-lessac-medium --download-dir voices
npm run dev   # Remotion Studio preview of the CaptionedReel template
```

## Pull request guidelines

- Keep changes small and focused; one feature or fix per PR.
- Describe what you changed and why.
- Test a real render before submitting:
  `python scripts/make_reel.py --script-file examples/script.txt --hook "Test hook" --name pr-test`
- Run `npm run typecheck` for TypeScript changes.
- Do not commit voice models, rendered videos, `node_modules/`, or personal
  footage/handles. Examples must use neutral placeholder handles.
- New caption styles should be optional props with sensible defaults, so
  existing commands keep working.

## Code of conduct

Be kind. Many contributors are students and first-time open-source users.
Constructive feedback only; no spam, no self-promotion in issues.
