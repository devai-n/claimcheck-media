# usage: python3 check_page.py page.html timing.json
# FORMAT v3 page check, before the full render. Exit 1 if any ERROR.
# Checks: JS errors, missed word timings, randomness, hook tag on frame 0 (max 4 words, big, in the safe zone),
# captions from frame 0, length 24-36 s, scenes, no receipt card before 10 s, a picture change at least every 2 s,
# Inter only, no italic, text size, safe zone (top 270, bottom 460, left 65, right 173 px), cut-off text,
# text overlapping captions, sonic logo, visual size, loop ending.
import sys, json, os, re, subprocess, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from render import open_page

page_path, timing_path = sys.argv[1:3]
timing = json.load(open(timing_path)); src = open(page_path, encoding='utf-8').read()
DUR = timing['duration']; ERR, WARN = [], []
if re.search(r'Math\.random|Date\.now|new Date|performance\.now', src): ERR.append('page uses randomness or the clock; render(t) must depend only on t')

JS = r'''(t)=>{ render(t); const out=[];
 const vis=el=>{let o=1,e=el;while(e&&e.nodeType===1){const cs=getComputedStyle(e);if(cs.display==='none'||cs.visibility==='hidden')return 0;
   o*=parseFloat(cs.opacity);const a=e.getAttribute('opacity');if(a!==null&&a!=='')o*=parseFloat(a);e=e.parentElement;}return o;};
 const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let n,k=0;
 while(n=tw.nextNode()){const el=n.parentElement; if(!n.textContent.trim()||!el||el.closest('script,style,defs,title'))continue;
   const isSvg=el instanceof SVGElement; let r;
   if(isSvg){r=el.getBoundingClientRect();}else{const rg=document.createRange();rg.selectNodeContents(n);r=rg.getBoundingClientRect();}
   if(r.width<1||r.height<1)continue; if(r.right<0||r.left>1080||r.bottom<0||r.top>1920)continue;
   const o=vis(el); if(o<0.5)continue; const cs=getComputedStyle(el); let sc=1;
   if(isSvg){const bb=el.getBBox(); sc=bb.height?r.height/bb.height:1;} else {const er=el.getBoundingClientRect(); sc=el.offsetWidth?er.width/el.offsetWidth:1;}
   const owner=el.closest('[id]'); out.push({all:n.textContent,txt:n.textContent.trim().slice(0,40),x0:r.left,y0:r.top,x1:r.right,y1:r.bottom,fam:cs.fontFamily,sty:cs.fontStyle,
     w:parseInt(cs.fontWeight),px:parseFloat(cs.fontSize)*sc,cap:!!el.closest('#cap'),id:owner?owner.id:'',rc:!!el.closest('.receipt'),k:k++});}
 return out;}'''
HOOKJS = r'''()=>{render(0);const h=[...document.querySelectorAll('.hook')].find(e=>{let o=1,x=e;while(x&&x.nodeType===1){const c=getComputedStyle(x);if(c.display==='none')return false;o*=parseFloat(c.opacity);x=x.parentElement;}return o>0.99;});
 if(!h) return null; const r=h.getBoundingClientRect(); return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,words:h.textContent.trim().split(/\s+/).length,
 px:parseFloat(getComputedStyle(h).fontSize)*(h.offsetWidth?r.width/h.offsetWidth:1),text:h.textContent.trim()};}'''

def shot(pg, t):
    pg.evaluate(f'render({t})'); return Image.open(io.BytesIO(pg.screenshot(type='jpeg', quality=60))).convert('RGB')

with sync_playwright() as p:
    b, pg, logs = open_page(p, page_path, timing)
    for l in logs:
        if l.startswith('error'): ERR.append('JS ' + l)
        elif 'Wt miss' in l: ERR.append('word not found for timing (fix the Wt() word): ' + l)
    if ERR and any(e.startswith('JS') for e in ERR): print('\n'.join('ERROR ' + e for e in ERR)); sys.exit(1)
    if not pg.evaluate('typeof SCN!=="undefined" && SCN.length>0'): print('ERROR not a FORMAT v3 page: call scenesSetup() in init()'); sys.exit(1)
    scn = pg.evaluate('SCN.map(s=>({id:s.id,at:s.at}))'); starts = [s['at'] for s in scn]
    evk = set(pg.evaluate('EVENTS.map(e=>e[0])'))
    if 'logo' not in evk: ERR.append('missing the sonic logo sound ("logo") on the answer/verdict word')
    if not 24 <= DUR <= 36: ERR.append(f'length {DUR} s outside 24-36 s (format v3): cut words with skill 1, never speed up the voice')
    if len(scn) < 5: ERR.append(f'only {len(scn)} scenes; use one full-screen scene per script line (5-10)')
    for i, s in enumerate(scn):
        end = scn[i+1]['at'] if i + 1 < len(scn) else DUR
        if end - s['at'] > 6.0: WARN.append(f'scene {s["id"]} lasts {end - s["at"]:.1f} s; split it (aim 2-4 s)')
    hook = pg.evaluate(HOOKJS)
    if not hook: ERR.append('no hook tag (.hook) fully visible on frame 0')
    else:
        if hook['words'] > 4: ERR.append(f'hook tag "{hook["text"]}" has {hook["words"]} words; max 4')
        if hook['px'] < 110: ERR.append(f'hook tag font {hook["px"]:.0f} px; min 110')
        if hook['top'] < 270 or hook['bottom'] > 1460 or hook['left'] < 65 or hook['right'] > 907: ERR.append(f'hook tag outside the safe zone ({hook})')
    if not pg.evaluate('(()=>{render(0);return document.getElementById("cap").textContent.trim().length>0})()'): ERR.append('no caption on frame 0 (captions start with the first word)')
    # layout samples every 0.5 s (plus the last frame); a sample within 0.3 s after a scene starts is "moving"
    T = sorted(set([round(x * 0.5, 2) for x in range(int(DUR / 0.5) + 1)] + [round(DUR - 0.05, 2)]))
    seen = set(); chars = set()
    for t in T:
        moving = any(0 < t - a < 0.3 for a in starts); bucket = WARN if moving else ERR; tag = 'moving' if moving else 'settled'
        items = pg.evaluate(JS, t)
        for it in items:
            chars.update(ch for ch in it['all'] if ord(ch) > 126 and not ch.isspace())
            lab = f'"{it["txt"]}" at {t:.2f}s ({tag})'; key = it['txt']
            if it['rc'] and t < 10: ERR.append(f'receipt card on screen before 10 s {lab}: move sources to the source line and the description')
            if 'inter' not in it['fam'].split(',')[0].lower(): ERR.append(f'non-Inter font {it["fam"]} {lab}')
            if it['sty'] != 'normal': ERR.append(f'italic/oblique text {lab}')
            if it['w'] < 500: WARN.append(f'weight {it["w"]} is thin {lab}')
            if it['px'] < 18: bucket.append(f'text too small ({it["px"]:.0f} px on screen, min 18; aim 24+) {lab}')
            elif it['px'] < 24 and key not in seen: WARN.append(f'small text ({it["px"]:.0f} px) {lab}')
            cut = it['x0'] < 0 or it['x1'] > 1080 or it['y0'] < 0 or it['y1'] > 1920
            out = it['y0'] < 270 or it['y1'] > 1460 or it['x0'] < 65 or it['x1'] > 907
            if cut: bucket.append(f'text cut off by the frame edge {lab}')
            elif out: bucket.append(f'text outside safe zone (x {it["x0"]:.0f}-{it["x1"]:.0f}, y {it["y0"]:.0f}-{it["y1"]:.0f}) {lab}')
            seen.add(key)
        for i, a in enumerate(items):
            for c in items[i+1:]:
                if a['id'] == c['id'] and not (a['cap'] or c['cap']): continue
                ix = min(a['x1'], c['x1']) - max(a['x0'], c['x0']); iy = min(a['y1'], c['y1']) - max(a['y0'], c['y0'])
                if ix > 4 and iy > 4:
                    small = min((a['x1']-a['x0'])*(a['y1']-a['y0']), (c['x1']-c['x0'])*(c['y1']-c['y0']))
                    if ix*iy > 0.15*small:
                        (bucket if (a['cap'] or c['cap']) else WARN).append(f'text overlaps text: "{a["txt"]}" / "{c["txt"]}" at {t:.2f}s ({tag})')
    # motion: grey 108x192 frames every 0.25 s, caption/source band (y 1200-1440) masked out
    MT = [round(x * 0.25, 2) for x in range(int(DUR / 0.25) + 1)]
    G = []; mask = np.ones((192, 108), bool); mask[120:144, :] = False
    for t in MT: G.append(np.asarray(shot(pg, t).convert('L').resize((108, 192), Image.BILINEAR), np.float32))
    D = [float(np.abs(G[i] - G[i-1])[mask].mean()) for i in range(1, len(G))]
    CH = [MT[i] for i, d in enumerate(D, start=1) if d >= 2.0]
    marks = [0.0] + CH + [DUR]; gaps = [(marks[i], marks[i+1]) for i in range(len(marks)-1) if marks[i+1] - marks[i] > 2.0]
    for a, c in gaps: ERR.append(f'no clear picture change from {a:.2f} s to {c:.2f} s ({c-a:.1f} s); add a beat (pop, zoom, new element) at least every 2 s')
    # visual size: share of the stage (x 65-1015, y 300-1200) that is not background, mid-scene
    hx = pg.evaluate('getComputedStyle(document.documentElement).getPropertyValue("--bg")').strip()
    bg = np.array([int(hx[i:i+2], 16) for i in (1, 3, 5)], np.float32)
    for i, s in enumerate(scn):
        end = scn[i+1]['at'] if i + 1 < len(scn) else DUR; tm = (s['at'] + end) / 2
        a = np.asarray(shot(pg, tm), np.float32)[300:1200, 65:1015]; share = float((np.abs(a - bg).sum(axis=2) > 60).mean())
        if share < 0.15: WARN.append(f'scene {s["id"]} at {tm:.1f}s: visual fills only {share*100:.0f}% of the stage; make it bigger')
    # loop: the last frame should lead back into frame 0
    f0 = np.asarray(shot(pg, 0).convert('L').resize((108, 192)), np.float32); fl = np.asarray(shot(pg, DUR - 0.05).convert('L').resize((108, 192)), np.float32)
    if float(np.abs(f0 - fl)[mask].mean()) > 12: WARN.append('the last frame does not look like frame 0; end on the opening picture so the Short loops')
    b.close()
print(f'motion: {len(CH)} picture changes in {DUR} s, longest still stretch {max(marks[i+1]-marks[i] for i in range(len(marks)-1)):.2f} s')
for ch in sorted(chars):   # every symbol must exist in Inter, or the browser silently swaps in another font
    r = subprocess.run(['fc-list', f':charset={ord(ch):x}', 'family'], capture_output=True, text=True).stdout
    if not re.search(r'(^|,)Inter( Display)?(,|$)', r, re.M): ERR.append(f'character "{ch}" (U+{ord(ch):04X}) is not in Inter; use another character or draw it')
ERR = list(dict.fromkeys(ERR)); WARN = list(dict.fromkeys(WARN))
for w in WARN: print('WARN ', w)
for e in ERR: print('ERROR', e)
print(f'\nRESULT: {len(ERR)} errors, {len(WARN)} warnings, {len(T)} layout moments and {len(MT)} motion frames checked')
sys.exit(1 if ERR else 0)
