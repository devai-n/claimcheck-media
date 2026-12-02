#!/bin/bash
# one-time setup per session (about 3 min, mostly the self-test). Prints SETUP OK at the end.
TK="$(cd "$(dirname "$0")" && pwd)"; cd "$TK"; fail(){ echo "SETUP FAILED: $1"; exit 1; }
python3 -c "import kokoro_onnx, soundfile, scipy, playwright, PIL" 2>/dev/null || pip install -q --break-system-packages kokoro-onnx soundfile scipy numpy playwright pillow || fail "pip install"
mkdir -p models
dl(){ [ -s "models/$1" ] && return 0; curl -sSL --fail --retry 2 -o "models/$1.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$1" && mv "models/$1.part" "models/$1"; }
dl kokoro-v1.0.int8.onnx || fail "download kokoro model"; dl voices-v1.0.bin || fail "download voices"
sha256sum -c --quiet <<SUMS || fail "model checksum (delete $TK/models and run again)"
6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb  models/kokoro-v1.0.int8.onnx
bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d  models/voices-v1.0.bin
SUMS
if [ ! -s rough.js ]; then d=$(mktemp -d); (cd "$d" && npm pack -q roughjs@4.6.6 >/dev/null && tar xzf roughjs-4.6.6.tgz) && cp "$d/package/bundled/rough.js" rough.js || fail "rough.js from npm"; fi
echo "6853af8619532f3939b156cd16824d2e14f31e71d3df306ad5558eeafacab194  rough.js" | sha256sum -c --quiet || fail "rough.js checksum"
[ -s nova.npy ] || python3 nova.py || fail "Nova voice"
fc-list | grep -q "Inter Display" || { (apt-get install -y -q fonts-inter || sudo apt-get install -y -q fonts-inter) >/dev/null 2>&1; fc-cache -f >/dev/null; }
fc-list | grep -q "Inter Display" || fail "Inter fonts missing (apt package fonts-inter)"
ls /usr/bin/google-chrome /usr/bin/chromium /usr/bin/chromium-browser >/dev/null 2>&1 || python3 -m playwright install chromium >/dev/null 2>&1 || fail "no Chrome/Chromium for rendering"
command -v ffmpeg >/dev/null || fail "ffmpeg missing"
# self-test: rebuild the FORMAT v3 worked example C01 (voice, page check incl. motion, sound mix) so a broken toolkit file is caught now
grep -q "FORMAT v3" template.html || fail "template.html is not FORMAT v3"
ST=$(mktemp -d); D="$ST/C01"; mkdir -p "$D"; ln -s "$TK/cc.js" "$TK/rough.js" "$D/"; cp template.html "$D/page.html"
cat > "$D/lines.txt" <<'TXT'
This call sounds like your mom. It's not her.
Scammers can copy a voice from a short clip posted online.
Then Mom calls, crying. She's in trouble. She needs money. Now.
That rush is the trick. They want you to pay before you check.
The FBI says: make a secret word with your family.
Real Mom knows it. A cloned voice doesn't.
Still unsure? Hang up. Call her back on the number you know.
Pick your word tonight. Because the next time your phone rings...
TXT
python3 voice.py "$D/lines.txt" "$D" >/dev/null || fail "self-test voice (C01)"
python3 check_page.py "$D/page.html" "$D/timing.json" > "$D/check.txt" || { cat "$D/check.txt"; fail "self-test page check (C01)"; }
python3 render.py "$D/page.html" "$D/timing.json" - x --events-out "$D/events.json" >/dev/null || fail "self-test events (C01)"
python3 mix.py "$D/voice.wav" "$D/events.json" "$D/mix.wav" 20 sun 1 >/dev/null && bash loudnorm.sh "$D/mix.wav" "$D/ln.wav" || fail "self-test sound (C01)"
rm -rf "$ST"
chmod +x loudnorm.sh new_video.sh; echo "SETUP OK  (toolkit: $TK; FORMAT v3; self-test passed)"
