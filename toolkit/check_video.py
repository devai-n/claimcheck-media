# usage: python3 check_video.py final.mp4 outdir
# FORMAT v3. Checks the finished file (size, fps, length 24-36 s, loudness, a picture change at least every 2 s)
# and makes: sheet.png (16 frames to look at), cover.png (frame 0.6 s), cover_grid.png (3:4 crop preview).
import sys, json, subprocess, re
import numpy as np
f, od = sys.argv[1:3]; ERR = []
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, text=True).stdout)
v = [s for s in pr['streams'] if s['codec_type'] == 'video'][0]; a = [s for s in pr['streams'] if s['codec_type'] == 'audio']
dur = float(pr['format']['duration'])
if (v['width'], v['height']) != (1080, 1920): ERR.append(f'size {v["width"]}x{v["height"]}, need 1080x1920')
if v['codec_name'] != 'h264' or v.get('pix_fmt') != 'yuv420p': ERR.append('video must be h264 yuv420p')
if eval(v['r_frame_rate']) != 30: ERR.append(f'fps {v["r_frame_rate"]}, need 30')
if not a: ERR.append('no audio track')
if not 24 <= dur <= 36.5: ERR.append(f'length {dur:.1f} s outside 24-36 s (format v3)')
lo = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', lo)[-1]); P = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', lo)[-1])
if not -15.5 <= I <= -13.0: ERR.append(f'loudness {I} LUFS, need about -14')
if P > -1.0: ERR.append(f'true peak {P} dBFS, need -1.0 or lower')
# motion: grey 108x192 frames at 4 fps, caption/source band (y 1200-1440) masked out; a change = mean difference of 2 or more
raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-vf', 'fps=4,scale=108:192,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
G = np.frombuffer(raw, np.uint8).reshape(-1, 192, 108).astype(np.float32); mask = np.ones((192, 108), bool); mask[120:144, :] = False
ch = [i / 4 for i in range(1, len(G)) if np.abs(G[i] - G[i-1])[mask].mean() >= 2.0]
marks = [0.0] + ch + [dur]; still = max(marks[i+1] - marks[i] for i in range(len(marks) - 1))
if still > 2.05: ERR.append(f'a still stretch of {still:.1f} s (need a picture change at least every 2 s)')
step = dur / 16
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f, '-vf', f"fps=1/{step:.3f},scale=270:-1,tile=8x2", '-frames:v', '1', f'{od}/sheet.png'])
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '0.6', '-i', f, '-frames:v', '1', f'{od}/cover.png'])
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{od}/cover.png', '-vf', 'crop=1080:1440:0:240,scale=540:-1', f'{od}/cover_grid.png'])
print(f'{v["width"]}x{v["height"]} {v["r_frame_rate"]} fps, {dur:.1f} s, loudness {I} LUFS, peak {P} dBFS, {len(ch)} picture changes, longest still {still:.2f} s')
for e in ERR: print('ERROR', e)
print('RESULT:', 'PASS' if not ERR else f'{len(ERR)} errors'); sys.exit(1 if ERR else 0)
