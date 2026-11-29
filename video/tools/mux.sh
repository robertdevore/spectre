#!/bin/sh
set -eu
cd "$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)"
mkdir -p dist
ffmpeg -nostdin -v error -y -i dist/spectre-render.mp4 -i assets/master.m4a -i spectre.en.srt \
  -map 0:v:0 -map 1:a:0 -map 2:0 -c:v copy -c:a copy -c:s mov_text -movflags +faststart \
  -metadata title="SPECTRE | One case, from image to receipt" \
  -metadata comment="Original SPECTRE score and effects. Narration by ElevenLabs Brian. Synthetic demo." \
  -metadata:s:s:0 language=eng -disposition:s:0 0 -t 64.2 dist/SPECTRE-walkthrough.mp4
