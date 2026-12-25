# Piper voices

Voice models are not committed (they are large). Download one here, e.g.:

```sh
python -m piper.download_voices en_US-lessac-medium --download-dir voices
```

Then run the pipeline with `--voice voices/en_US-lessac-medium.onnx`
(or set the `PIPER_VOICE` environment variable).
