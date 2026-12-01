#!/bin/bash
# Print the times when a screen region visibly changes (card flip, score reveal, chip tap),
# to place cuts and tap ripples on real events instead of guessing.
# usage: bash changes.sh clip.mp4 <w:h:x:y> [min_delta=2]
set -e
txt=$(mktemp)
ffmpeg -v error -i "$1" -vf "crop=$2,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=$txt" -f null -
python3 - "$txt" "${3:-2}" <<'PY'
import re, sys
vals, t = [], 0
for line in open(sys.argv[1]):
    m = re.search(r'pts_time:([\d.]+)', line)
    if m: t = float(m.group(1))
    m = re.search(r'YAVG=([\d.]+)', line)
    if m: vals.append((t, float(m.group(1))))
prev, last = None, -9
for t, y in vals:
    if prev is not None and abs(y - prev) > float(sys.argv[2]) and t - last > 0.4:
        print(f'{t:.2f}s  frame {round(t * 30)}  {prev:.1f} -> {y:.1f}')
        last = t
    prev = y
PY
rm -f "$txt"
