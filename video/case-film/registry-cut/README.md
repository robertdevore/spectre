# SPECTRE · Case 014 Registry Cut

[Download the 480p phone version](delivery/SPECTRE-Case-014-Registry-480p.mp4)

This 33-second film opens with the benefit to the operator. It then follows one live case through two-face detection, face selection, comparison against the authorized case registry, candidate review and an authenticated review receipt. The final scene shows where that workflow applies, from case review to consented identity checks.

## What the film shows

The four subjects are fictional. The application ran its ordinary local processing path against the case registry. YuNet produced face boxes and landmarks. SFace embeddings were compared by cosine similarity. The top candidate was Adrian Rook with a score of 0.9701075590773777. The operator confirmed the result in a separate action.

The registry preview flashes all four eligible reference portraits during the recorded comparison interval. Its display order serves the edit. The result card appears when the application returns its candidate, and the confirmation label appears when the operator records the decision. The comparison score is a model measurement.

The capture plays at its original speed. The title holds across the recorder's blank lead-in, and the camera crops the live frame during detection. The review panel uses the aligned probe and enrolled reference returned by the application. See [the captured case timings and observations](assets/case-timing.json) and [the review receipt](assets/case-receipt.png).

## Rebuild

From this directory in an installed SPECTRE checkout, use Python with NumPy, FFmpeg with x264, Chrome and HyperFrames. The film can be rebuilt using its checked-in media.

```sh
../../../.venv/bin/python prepare.py
HYPERFRAMES_BROWSER_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
PRODUCER_HEADLESS_SHELL_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  npx --yes hyperframes@0.9.106 render --fps 30 --workers 3 \
  --video-frame-format jpg --quality looks --output dist/registry-final-render.mp4
./export.sh dist/registry-final-render.mp4
```

Both MP4 exports include selectable English captions. [Read the transcript](transcript.md).

Run `node ../capture.cjs --registry-cut` to record a new live take in an isolated instance. Check the source's first painted frame and update `CAPTURE_LEAD_IN` before preparing a new take. The narration uses ElevenLabs Brian and the score re-edits the original ElevenLabs Music 2.5 cue from the prior film. [Read the original music brief](../music-brief.txt).

## Delivery verification

The 480p export is 854 × 480 at 30 fps with AAC stereo and four optional English caption cues. The two MP4s decoded through all 982 frames. Visual checks covered all four different portraits, both candidate states, the proof screen and the closing fade. The phone file measured −16.58 LUFS integrated and −1.43 dBTP. SHA-256 is `ce15728749402a31992a428b085915a3440fa884a932607520b2ea89cf773012`.

HyperFrames passed its runtime and layout checks. Its craft checks flagged the intentionally fast preview labels, small interface copy and the hold on the receipt.
