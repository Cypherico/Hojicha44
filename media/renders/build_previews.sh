#!/usr/bin/env bash
# Build gallery and README WebPs from the candidate's full-resolution sources.
set -euo pipefail
out="${1:-media/renders/output/v0.6.1}"
mkdir -p "$out/previews"
magick hardware/layout/generated/v2/keymap.png -quality 92 "$out/previews/base-keymap.webp"
for pair in bright/hero:hero-bright bright/exploded:exploded-bright \
            bright/top:top-bright dark/hero:hero-dark play/bright/hero:hero-play; do
  magick "$out/${pair%:*}.png" -resize 2160x1350 -quality 90 \
    "$out/previews/${pair#*:}.webp"
done
