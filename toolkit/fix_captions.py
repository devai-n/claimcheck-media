# usage: python3 fix_captions.py timing.json "twenty seventeen=2017" "three meters=3 meters" ...
# Captions show digits; the voice reads words. Merges each spoken phrase into one caption word.
import sys, json, re
p = sys.argv[1]; T = json.load(open(p)); n = 0
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
for rule in sys.argv[2:]:
    src, dst = rule.split("=", 1); key = [norm(w) for w in src.split()]
    for ln in T["lines"]:
        W = ln["words"]; i = 0
        while i <= len(W)-len(key):
            if [norm(w["w"]) for w in W[i:i+len(key)]] == key:
                last = W[i+len(key)-1]["w"]; tail = re.search(r"[.,?:!]*$", last).group(0)
                W[i:i+len(key)] = [{"w": dst + ("" if re.search(r"[.,?:!]$", dst) else tail), "s": W[i]["s"], "e": W[i+len(key)-1]["e"]}]; n += 1
            i += 1
json.dump(T, open(p, "w"), indent=1); print("merged", n, "phrases")
for ln in T["lines"]: print(" ".join(w["w"] for w in ln["words"]))
