# Drop paused spans from a game recording made with play.sh.
# The paused overlay is detected by the average brightness of a region (the Resume button).
# usage: python3 cutpauses.py in.webm out.mp4 <w:h:x:y> <thresh> <countdown_sec> <first_start> [tail_end]
#   crop: a region that is bright only while the pause overlay is shown (e.g. the Resume button)
#   thresh: YAVG above it = paused; measure it with changes.sh on a paused/unpaused span
#   countdown_sec: time skipped after each resume (the 3-2-1 countdown)
#   first_start: where the first kept segment begins (skip intro overlays showing user names)
import re
import subprocess
import sys

src, out, crop = sys.argv[1], sys.argv[2], sys.argv[3]
thr, cd, first = float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
tail = float(sys.argv[7]) if len(sys.argv) > 7 else None
w, h, x, y = crop.split(':')
txt = out + '.y.txt'
subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf',
                f'crop={w}:{h}:{x}:{y},signalstats,metadata=print:key=lavfi.signalstats.YAVG:file={txt}',
                '-f', 'null', '-'], check=True)
vals, t = [], None
for line in open(txt):
    m = re.search(r'pts_time:([\d.]+)', line)
    if m:
        t = float(m.group(1))
    m = re.search(r'YAVG=([\d.]+)', line)
    if m:
        vals.append((t, float(m.group(1)) > thr))
dur = vals[-1][0]
segs, start, prev = [], 0.0, False
for t, paused in vals:
    if paused and not prev:
        segs.append((start, t - 0.04))
    if not paused and prev:
        start = t + cd
    prev = paused
if not prev:
    segs.append((start, tail or dur))
segs[0] = (first, segs[0][1])
segs = [(a, b) for a, b in segs if b - a > 0.2]
print(segs)
parts = ''.join(f'[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}];' for i, (a, b) in enumerate(segs))
fc = parts + ''.join(f'[v{i}]' for i in range(len(segs))) + f'concat=n={len(segs)}:v=1:a=0,fps=30[o]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', fc, '-map', '[o]',
                '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', out], check=True)
