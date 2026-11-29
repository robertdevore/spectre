#!/bin/sh
set -eu
cd "$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
project_dir=$PWD
scratch=$(mktemp -d "${TMPDIR:-/tmp}/spectre-bookends.XXXXXX")
trap 'find "$scratch" -depth -delete' EXIT
mkdir -p dist "$scratch/assets"
cp bookends.template "$scratch/index.html"
cp style.css "$scratch/style.css"
cp -R compositions "$scratch/compositions"
cp assets/gsap.min.js assets/mark.svg "$scratch/assets/"
npx hyperframes@0.9.106 render "$scratch" --fps 30 --workers 2 --quality looks --output "$project_dir/dist/bookends.mp4"
