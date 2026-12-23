"""Navigation: the shot SG calculator has its own tab (SG Calc) next to Analysis, reachable any time, including mid-round.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/nav/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8728', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    for W, H in [(320, 640), (390, 844), (1440, 900)]:
        pg = br.new_page(viewport={'width': W, 'height': H}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('window.__SL_TEST=true;window.__SL_SECS_OPEN=true'); pg.goto('http://127.0.0.1:8728/'); pg.evaluate('localStorage.clear()'); pg.reload()
        labels = pg.evaluate("[...document.querySelectorAll('nav button[data-v]')].map(b => b.textContent)")
        check(f'{W}px: tabs are Play, Analysis, SG Calc, Caddy, History, Reference', labels == ['Play', 'Analysis', 'SG Calc', 'Caddy', 'History', 'Reference'], labels)
        hs = pg.evaluate("[...document.querySelectorAll('nav button[data-v]')].map(b => Math.round(b.getBoundingClientRect().height))")
        one = pg.evaluate("[...document.querySelectorAll('nav button[data-v]')].every(b => b.scrollWidth <= b.clientWidth + 1)")
        check(f'{W}px: every tab label fits on one line', len(set(hs)) == 1 and one, (hs, one))
        if W == 390:
            # Start a round, go to hole 3, open SG Calc, come back: same round, same hole
            pg.click('button[data-a=nav][data-v=play]'); pg.click('button[data-a=start]')
            check('Play: no Round entry / calculator toggle any more', pg.locator('.sectog').count() == 0 and 'Shot SG calculator' not in pg.inner_text('main'))
            pg.evaluate("() => { const T = window.__SL_TEST, s = T.state, r = s.rounds.find(x => x.id === s.activeId); r.cur = 2; T.render() }")
            pg.click('button[data-a=nav][data-v=shot]')
            check('SG Calc tab opens the calculator and is highlighted', 'Single-shot strokes gained' in pg.inner_text('main') and pg.locator('nav button[data-v=shot].on').count() == 1 and pg.locator('nav button.on').count() == 1)
            pg.fill('#f-ssd', '150'); pg.click('button[data-a=nav][data-v=summary]'); pg.click('button[data-a=nav][data-v=shot]')
            check('Calculator inputs are kept when switching tabs', pg.input_value('#f-ssd') == '150')
            pg.click('button[data-a=nav][data-v=play]')
            check('Back to Play: the round in progress, same hole', 'Hole 3' in pg.inner_text('.holehead h2'))
            pg.screenshot(path='/tmp/nav390.png')
        if W == 1440:
            pg.click('button[data-a=nav][data-v=shot]')
            check('Desktop: SG Calc in the sidebar, calculator kept to entry width', pg.locator('nav button[data-v=shot].on').count() == 1 and pg.evaluate("document.getElementById('app').getBoundingClientRect().width") <= 640)
        pg.close()
    check('no uncaught errors', not errs, '; '.join(errs))
    br.close()
srv.terminate()
print(f"\n{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)
