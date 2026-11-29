# SPECTRE · One case, from image to receipt

A 64.2-second product walkthrough built in HyperFrames. Captures show the real SPECTRE 0.1.0 demo with synthetic portraits. The walkthrough follows detection, consent-scoped comparison, manual review, case receipts and revocation.

## Files

- `dist/SPECTRE-walkthrough.mp4` is the 1080p delivery with the mastered stereo mix and optional English captions.
- `transcript.md` is the narration script. `spectre.en.srt` is the same narration in editorially timed captions.
- `index.html`, `compositions/`, `style.css` and `motion.js` are the editable HyperFrames project.
- `assets/score.flac`, `assets/narration.flac` and `assets/effects.flac` are separate stems.
- `assets/master.m4a` is the mix shared by the editable project and delivery.
- `assets/takes/` contains the seven cached ElevenLabs Brian voice takes.

## Open and render

Run these from this directory. HyperFrames 0.9.106, Node, FFmpeg and Chrome are required. The original audio is cached locally.

```sh
npx hyperframes@0.9.106 preview
npx hyperframes@0.9.106 check --json
HYPERFRAMES_BROWSER_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  npx hyperframes@0.9.106 render --fps 30 --workers 1 --quality standard --output dist/spectre-render.mp4
./tools/mux.sh
```

The HyperFrames CLI checks for one GiB of free scratch space. This project also includes `tools/stream.mjs`, which takes the installed HyperFrames 0.9.106 producer module and Chrome executable paths. It uses the same producer with one capture worker and feeds frames straight into the encoder.

The preview can also open in the HyperFrames desktop app. Run `../.venv/bin/python tools/compose.py` to regenerate authored blocks and caption timing. Run `../.venv/bin/python tools/audio.py` to rebuild the original mix from the cached takes. `tools/voice.py` reads cached takes by default. Its `--generate` flag makes an ElevenLabs request for a missing or edited line.

To capture fresh demo imagery, run `node tools/capture.cjs` from an installed SPECTRE checkout. Set `SPECTRE_PLAYWRIGHT` to a Playwright Core installation if the optional test module is elsewhere. Capture uses a separate temporary local demo registry.

To try the application from a fresh install, follow the [demo quick start](../README.md#synthetic-demonstration).

The [Case 014 recut](case-film/README.md) follows one continuous comparison at the original speed and uses a replacement orchestral-electronic score.
