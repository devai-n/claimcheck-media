# usage: python3 render.py page.html timing.json audio.wav out.mp4
#        python3 render.py page.html timing.json - x --events-out events.json
#        python3 render.py page.html timing.json - prefix --frames 0.1,5.2,9.8   (PNG per time: prefix_05.20.png)
import sys, json, subprocess, os, time, shutil
from playwright.sync_api import sync_playwright
def chrome_path():
    for c in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(c): return c
    return None  # fall back to Playwright's own Chromium (python3 -m playwright install chromium)
def open_page(p, page_path, timing):
    b = p.chromium.launch(executable_path=chrome_path(), args=['--force-device-scale-factor=1', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--no-first-run', '--disable-sync', '--disable-background-networking', '--disable-component-update'])
    pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    logs = []; pg.on('console', lambda m: logs.append(m.type + ': ' + m.text)); pg.on('pageerror', lambda e: logs.append('error: ' + str(e)))
    pg.goto('file://' + os.path.abspath(page_path)); pg.evaluate('document.fonts.ready')
    try: pg.evaluate('t=>{window.TIMING=t; init();}', timing)
    except Exception as e: logs.append('error: init() failed: ' + str(e).split('\n')[0].replace('Page.evaluate: ', ''))
    return b, pg, logs
if __name__ == '__main__':
    page_path, timing_path, audio, out = sys.argv[1:5]
    timing = json.load(open(timing_path)); fps = 30
    with sync_playwright() as p:
        b, pg, logs = open_page(p, page_path, timing)
        errs = [l for l in logs if l.startswith('error')]
        if errs: print('\n'.join(errs)); sys.exit(1)
        if '--events-out' in sys.argv:
            open(sys.argv[sys.argv.index('--events-out')+1], 'w').write(pg.evaluate('JSON.stringify(window.EVENTS)'))
            print('events:', pg.evaluate('window.EVENTS.length')); b.close(); sys.exit(0)
        if '--frames' in sys.argv:
            for t in [float(x) for x in sys.argv[sys.argv.index('--frames')+1].split(',')]:
                pg.evaluate(f'render({t})'); pg.screenshot(path=f'{out}_{t:05.2f}.png')
            b.close(); sys.exit(0)
        n = int(round(timing['duration']*fps)); tmp = out[:-4] + '.part.mp4'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'mjpeg', '-i', '-',
                               '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                               '-r', str(fps), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        t0 = time.time()
        for i in range(n):
            pg.evaluate(f'render({i/fps})'); ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
        ff.stdin.close(); rc = ff.wait(); b.close()
        if rc == 0: os.replace(tmp, out)
        print(f'{n} frames in {time.time()-t0:.0f}s rc={rc}'); sys.exit(rc)
