# usage: python3 voice.py lines.txt outdir
# lines.txt: one script line (beat) per row, exactly as written in the script; optional "0.95|text" sets speed.
# writes outdir/voice.wav and outdir/timing.json (FORMAT v3: voice starts at 0.06 s; duration = last word + 1.0 s, then the video loops)
import sys, os, json, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
TK = os.path.dirname(os.path.abspath(__file__))
lines_path, outdir = sys.argv[1:3]
k = Kokoro(f"{TK}/models/kokoro-v1.0.int8.onnx", f"{TK}/models/voices-v1.0.bin")
nova = np.load(f"{TK}/nova.npy").astype(np.float32)
sr = 24000; chunks = [np.zeros(int(0.06*sr), np.float32)]; timing = []; t = 0.06
L = [l.strip() for l in open(lines_path, encoding="utf-8") if l.strip()]
for i, raw in enumerate(L):
    sp, text = (float(raw.split('|')[0]), raw.split('|', 1)[1].strip()) if re.match(r"^\d(\.\d+)?\|", raw) else (1.0, raw)
    if not 0.9 <= sp <= 1.1: sys.exit(f"speed {sp} outside 0.9-1.1 on line {i+1}")
    s, sr = k.create(text, voice=nova, speed=sp, lang="en-us", sentence_pause=0.30, clause_pause=0.12)
    s = np.asarray(s, np.float32); nz = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, nz[0]-int(0.05*sr)): min(len(s), nz[-1]+int(0.08*sr))]
    d = len(s)/sr; words = re.findall(r"\S+", text)
    w8 = [len(re.sub(r"[^A-Za-z0-9]", "", w)) + 2.5 + (3 if re.search(r"[.,?:!]$", w) else 0) for w in words]
    cur = t; wt = []
    for w, ww in zip(words, w8):
        dd = d*ww/sum(w8); wt.append({"w": w, "s": round(cur, 3), "e": round(cur+dd, 3)}); cur += dd
    timing.append({"line": text, "s": round(t, 3), "e": round(t+d, 3), "words": wt})
    gap = 0.22 if i < len(L)-1 else 1.2
    chunks += [s, np.zeros(int(gap*sr), np.float32)]; t += d + gap
v = np.concatenate(chunks); sf.write(f"{outdir}/voice.wav", v, sr)
dur = round(timing[-1]["e"] + 1.0, 2)
json.dump({"duration": dur, "lines": timing}, open(f"{outdir}/timing.json", "w"), indent=1)
print("video duration", dur, "s (voice", round(timing[-1]["e"], 2), "s)")
for x in timing: print(f'{x["s"]:6.2f} {x["e"]:6.2f}  {x["line"]}')
if not 24 <= dur <= 36: print("WARNING: video length outside 24-36 s (format v3). Cut words in skill 1, do not speed up the voice.")
