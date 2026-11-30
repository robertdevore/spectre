#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

picture=${1:-dist/expanded-render.mp4}
cut=${2:-Expanded}
master="dist/SPECTRE-Case-014-Registry-${cut}.mp4"
phone="dist/SPECTRE-Case-014-Registry-${cut}-480p.mp4"

ffmpeg -nostdin -v error -y -i "$picture" -i assets/mix.m4a -i registry-cut.en.srt \
  -map 0:v -map 1:a -map 2:s -c:v copy -c:a copy -c:s mov_text \
  -metadata title="SPECTRE | Case 014 Registry Cut" -metadata:s:s:0 language=eng \
  -disposition:s:0 0 -movflags +faststart "$master"
ffmpeg -nostdin -v error -y -i "$master" -map 0:v -map 0:a -map 0:s \
  -vf 'scale=854:480:flags=lanczos,setsar=1' -c:v libx264 -preset fast -crf 22 \
  -pix_fmt yuv420p -c:a aac -b:a 112k -c:s copy -movflags +faststart "$phone"
