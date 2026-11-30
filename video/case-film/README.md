# SPECTRE · Case 014

A 20-second case film. The edit identifies Adrian Rook as the reference lead, then follows one uninterrupted workstation capture through detection of both faces, selection of Face 1, the case-scoped comparison and manual confirmation. A camera move enlarges both faces during the first scan, then returns to the full workspace. The live segment plays at its captured speed.

The [Registry Cut](registry-cut/README.md) is the newer edit, with all four authorized reference portraits, the live candidate reveal and a longer close.

## Files

- `dist/SPECTRE-Case-014.mp4` is the 1080p film. `dist/SPECTRE-Case-014-480p.mp4` is the phone version.
- [Download the 480p phone export](delivery/SPECTRE-Case-014-480p.mp4) from the private GitHub repository.
- `index.html` is the full editable HyperFrames sequence. `bookends.template` defines the two title shots as an intermediate composition.
- `transcript.md` and `case-014.en.srt` contain the narration and optional captions.
- `assets/case-score.mp3` is the original instrumental cue. `music-brief.txt` preserves its commission. The mixed master is `assets/mix.m4a`.

## Reproduce the edit

```sh
HYPERFRAMES_BROWSER_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  ./render-bookends.sh
../../.venv/bin/python finish.py
```

The edit joins the HyperFrames title shots to the actual browser capture. This preserves the original timing of the workstation interaction. Run `node capture.cjs` to capture a new take from an installed SPECTRE checkout. It provisions an isolated instance and enrolls authorized fictional fixtures. Use `acquire.py` only when a new voice take or score is required.

## Provenance

The case is staged with the project's fictional images. The desktop application used its regular live-mode intake and comparison path. The sweep is the application's processing visualization with its line strengthened for the camera. Bounds, landmarks, candidates and the manual decision came from the running application. `assets/case-timing.json` records the corresponding responses and time marks.

The replacement score was generated with ElevenLabs Music 2.5 from an original instrumental brief. Only the brief and narration were sent to the provider. Narration uses stock voice Brian. [ElevenLabs Music compose API](https://elevenlabs.io/docs/api-reference/music/compose)
