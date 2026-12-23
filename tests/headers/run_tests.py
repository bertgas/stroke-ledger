"""Hole entry section headers: what is needed / what was logged is never cut off, in any state, both styles, on small phones.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/headers/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8776', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
FULL = "{fw: 'L', lie: 'R', lt: 1, ap: 'd', at: 1, gir: 'SR', gd: 'c', gl: 'R', putts: 3, pt: 1, pd: ['f', 'b', 'a'], dd: 255, score: 6}"
STATES = {'new hole': '{}', 'missed green, no chip': "{fw: 'H', lie: 'F', gir: 'SL'}", 'everything logged': FULL,
          'score changed': FULL[:-1] + ", done: true}", 'dispersion conflict': FULL[:-1] + ", xT: 20, dside: {xT: 'R'}}"}
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.__SL_TEST=true'); pg.goto('http://127.0.0.1:8776/')
    for w in (320, 375, 390, 430):
        pg.set_viewport_size({'width': w, 'height': 844}); bad = []; tall = 0; seen = set()
        for mode in ('all', 'guided'):
            for nm, h in STATES.items():
                pg.evaluate("""([mode, o, step]) => { const T = window.__SL_TEST, s = T.state; s.entryMode = mode; s.entryHide = ['+disp']; s.gPos = null; s.secHole = null; s.optPanel = false;
                  s.rounds = [{id: 'h' + Math.random(), date: '2026-12-23', course: 'C', nHoles: 18, yds: Array(18).fill(400), cur: 0, finished: false, holes: Array.from({length: 18}, (_, i) => Object.assign(T.newHole(4), i ? {} : eval('(' + o + ')')))}];
                  s.activeId = s.rounds[0].id; s.view = 'play'; T.render(); if (step) T.act('step', '1') }""", [mode, h, nm == 'score changed'])
                r = pg.evaluate("""() => [...document.querySelectorAll('.sech')].map(e => { const s = e.querySelector('.sum'), k = s.getBoundingClientRect(), b = (e.querySelector('.sgo') || e.querySelector('i')).getBoundingClientRect(), t = e.querySelector('b').getBoundingClientRect();
                  return [s.textContent, s.scrollWidth <= s.clientWidth + 1 && getComputedStyle(s).textOverflow !== 'x' && (getComputedStyle(s).whiteSpace === 'normal' || s.scrollWidth <= s.clientWidth), k.width === 0 || k.right <= b.left + 1 || k.top >= b.bottom, t.right <= b.left + 1, e.offsetHeight] })""")
                for t, a, b, c, hh in r:
                    seen.add(t); tall = max(tall, hh)
                    if not (a and b and c): bad.append((mode, nm, t))
        check(f'{w}px: every header message shown in full, clear of the button', not bad, bad[:5])
        check(f'{w}px: headers stay compact', tall <= (72 if w < 390 else 58), tall)
        check(f'{w}px: covers the long messages', any('approach result' in x for x in seen) and any('chip distance, lie' in x for x in seen) and any('score changed' in x for x in seen) and any('shape or dispersion' in x for x in seen), seen)
    check('No page errors', not errs, errs)
    if len(sys.argv) > 2:
        pg.set_viewport_size({'width': 390, 'height': 844})
        for i, nm in enumerate(('new hole', 'missed green, no chip', 'everything logged')):
            pg.evaluate("""([o]) => { const T = window.__SL_TEST, s = T.state; s.entryMode = 'all'; s.secHole = null; Object.assign(s.rounds[0], {id: 'p' + Math.random()}); s.activeId = s.rounds[0].id; s.rounds[0].holes[0] = Object.assign(T.newHole(4), eval('(' + o + ')')); T.render(); scrollTo(0, 0) }""", [STATES[nm]]); pg.wait_for_timeout(200); pg.screenshot(path=f'{sys.argv[2]}/hd{i}.png')
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)
