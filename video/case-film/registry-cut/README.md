# SPECTRE · Case 014 Registry Cut

[Download the single-portrait cut in 1080p](delivery/SPECTRE-Case-014-Registry-Single-Portrait-1080p.mp4) · [Previous 480p cut](delivery/SPECTRE-Case-014-Registry-Expanded-480p.mp4)

This case film opens with the operator benefit, then follows an uninterrupted application capture through two-face detection, face selection, case-scoped comparison and manual review. It closes on a review receipt and consented use cases.

## What the film shows

The case contains 54 fictional subjects with one reference each. SPECTRE enrolled them in an isolated local instance and evaluated all 54 eligible templates during the recorded comparison. YuNet produced face boxes and landmarks. SFace produced the embeddings scored by cosine similarity. The system returned Adrian Rook as its top candidate at 0.970107423407592. A separate operator action confirmed the result.

A single reticle shows the 54 stored reference thumbnails one at a time. The four main titles use Departure Mono, bundled under the [SIL Open Font License](assets/fonts/DepartureMono-LICENSE.txt). It opens as a scope preview before the operator initiates comparison, then transitions to comparison-in-progress and resolves on the recorded candidate. It does not depict the internal execution order. The live plate plays at its original speed and skips only the capture's blank frames. See [the captured API observations and time marks](assets/case-timing.json) and [the review receipt](assets/case-receipt.png).

## Rebuild

From this directory in an installed SPECTRE checkout, use Python with NumPy, FFmpeg with x264, Chrome and HyperFrames. The film can be rebuilt using its checked-in media.

```sh
../../../.venv/bin/python prepare.py
HYPERFRAMES_BROWSER_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
PRODUCER_HEADLESS_SHELL_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  npx --yes hyperframes@0.9.106 render --fps 30 --workers 3 \
  --video-frame-format jpg --quality delivery --output dist/single-frame-render.mp4
./export.sh dist/single-frame-render.mp4 Single-Portrait
```

Both MP4 exports include selectable English captions. [Read the transcript](transcript.md).

Run `node ../capture.cjs --registry-cut` to record a new live take. The four original references come from the project fixtures. The 50 additional synthetic portraits in [fixtures](fixtures/) were generated with the built-in image generator as two evenly tiled 5 × 5 contact sheets, then cropped and saved as WebP for enrollment. Both prompts requested distinct fictional adults in front-facing photoreal headshots with neutral expression, visible eyes, plain clothes, full head and shoulders, and no labels, gutters or duplicates. The first sheet used cooler slate daylight and an age range of about 25 to 70. The second used warmer gray directional light and an age range of about 30 to 75. The reel uses the thumbnails returned from enrollment, which are separate from the source crops.

The prior edit's narration uses ElevenLabs Brian, and the score re-edits the original ElevenLabs Music 2.5 cue. [Read the original music brief](../music-brief.txt).
