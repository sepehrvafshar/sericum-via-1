"""Align the screencast to the stage clock using the magenta sync flash, then encode 1920x1080/30 fps H.264."""
import json, sys, subprocess
from PIL import Image
meta = json.load(open(sys.argv[1])); frames, end = meta['frames'], meta['end']
start = None
for i, f in enumerate(frames):
    r, g, b = Image.open(f['file']).convert('RGB').getpixel((6, 6))
    if r > 200 and g < 80 and b > 200: start = i; break
if start is None:  # fall back to the JS clock (offsets measured at <0.02 s)
    start = max(0, min(range(len(frames)), key=lambda i: abs(frames[i]['ts'] - meta['t0'])))
    t0 = meta['t0']
else:
    t0 = frames[start]['ts']
print(f'sync frame {start}, clock offset vs JS {t0 - meta["t0"]:+.3f}s')
used = frames[start:]
# paint over the flash: reuse the sync frame's neighbourhood? simpler: start one frame before and let the flash last ~10 frames hidden by crop-free overlay
lines = ['ffconcat version 1.0']
for i, f in enumerate(used):
    s = f['ts'] - t0; e = (used[i + 1]['ts'] if i + 1 < len(used) else t0 + end) - t0
    if s >= end: break
    d = min(e, end) - s
    if d > 0: lines += [f"file '{f['file']}'", f'duration {d:.4f}']
lines.append(f"file '{used[-1]['file']}'")
lst = sys.argv[1].replace('.json', '.txt'); open(lst, 'w').write('\n'.join(lines) + '\n')
# cover the 12px flash corner with the pixels next to it for the first half second
vf = "fps=30,scale=1920:1080:flags=lanczos,split[a][b];[b]crop=18:18:20:20[p];[a][p]overlay=0:0:enable='lt(t,1.2)',scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p"
subprocess.run([sys.argv[3], '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-filter_complex', vf,
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-t', str(end), sys.argv[2]], check=True)
print('ok')
