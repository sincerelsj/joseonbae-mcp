#!/usr/bin/env bash
# Render one composition to a 1920x1080 30fps H.264 MP4 for the main video, and a 720px GIF preview.
# usage: scripts/render.sh <compositionId>        e.g. scripts/render.sh p1-role-survey
# Adapted from alpha-agent-v3 tools/release-gif/scripts/render.sh (macOS stat, MP4 kept as the deliverable).
set -euo pipefail
cd "$(dirname "$0")/.."
ID=${1:?usage: scripts/render.sh <compositionId>}
mkdir -p out
npx tsc --noEmit -p .
npx remotion render "$ID" "out/$ID.mp4" --codec=h264 --crf=18 2>&1 | tail -1
PAL=$(mktemp -t pal).png
npx remotion ffmpeg -loglevel error -y -i "out/$ID.mp4" -vf "scale=720:-1:flags=lanczos,palettegen=stats_mode=diff:max_colors=256" -frames:v 1 -update 1 "$PAL"
npx remotion ffmpeg -loglevel error -y -i "out/$ID.mp4" -i "$PAL" \
  -lavfi "[0:v]scale=720:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" -r 12 -loop 0 "out/$ID.gif"
rm -f "$PAL"
echo "done: out/$ID.mp4 ($(stat -f%z "out/$ID.mp4") bytes), out/$ID.gif ($(stat -f%z "out/$ID.gif") bytes)"
