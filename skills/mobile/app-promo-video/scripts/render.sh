#!/bin/bash
# usage: [ENGINE_DIR=<remotion project>] bash render.sh <composition-id> <out.mp4> [props-json]
# Renders with Remotion, then normalises loudness to -14 LUFS / -1 dBTP (two-pass loudnorm).
set -euo pipefail
cd "${ENGINE_DIR:-.}"
id=$1
out=$2
props=${3:-{\}}
tmp="${out%.mp4}.raw.mp4"
mkdir -p "$(dirname "$out")"
npx remotion render src/index.ts "$id" "$tmp" --props="$props" --log=error
stats=$(ffmpeg -hide_banner -nostats -i "$tmp" -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
get() { echo "$stats" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
ffmpeg -v error -y -i "$tmp" -c:v copy -c:a aac -b:a 192k -ar 48000 \
  -af "loudnorm=I=-14:TP=-1:LRA=11:measured_I=$(get input_i):measured_TP=$(get input_tp):measured_LRA=$(get input_lra):measured_thresh=$(get input_thresh):offset=$(get target_offset):linear=true" \
  -movflags +faststart "$out"
rm -f "$tmp"
ffmpeg -hide_banner -nostats -i "$out" -af ebur128=peak=true -f null - 2>&1 | awk '/Integrated/{f=1} f&&/I:|Peak:/' | head -2
