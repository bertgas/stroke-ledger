"""Light / dark toggle: on every tab, in the full-screen map, on the legal pages; follows the device until used; remembered.
Needs: pip install playwright && playwright install chromium. Usage from the repo root: python3 tests/theme/run_tests.py ."""
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(sys.argv[1]).resolve()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8772', '--bind', '127.0.0.1', '-d', str(REPO)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if not ok else ''))
with sync_playwright() as pw:
    br = pw.chromium.launch(); cx = br.new_context(viewport={'width': 390, 'height': 844}, color_scheme='light'); pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    U = 'http://127.0.0.1:8772/'; pg.add_init_script('window.__SL_TEST=true'); pg.goto(U)
    bg = lambda p=None: (p or pg).evaluate("getComputedStyle(document.body).backgroundColor"); W, B = 'rgb(255, 255, 255)', 'rgb(0, 0, 0)'
    check('Starts with the device: light', bg() == W); pg.emulate_media(color_scheme='dark'); pg.wait_for_timeout(100); check('Follows the device to dark', bg() == B); pg.emulate_media(color_scheme='light')
    pg.click('nav [data-theme-toggle]'); check('Toggle: dark, browser bar color too', bg() == B and pg.evaluate("[...document.querySelectorAll('meta[name=theme-color]')].every(m => m.content === '#000000')"))
    check('Page and root carry the plain color iOS samples', pg.evaluate("[document.documentElement, document.body].every(e => e.style.backgroundColor === 'rgb(0, 0, 0)')"))
    n = pg.evaluate("[...document.body.children].filter(e => e.style.position === 'fixed' && e.style.height === '6px').map(e => e.style.backgroundColor)")
    check('Top strip shown in the new color so iOS re-reads it', n == ['rgb(0, 0, 0)'], n)
    pg.wait_for_timeout(1000); check('...then gone', pg.evaluate("[...document.body.children].filter(e => e.style.height === '6px').length") == 0)
    pg.click('nav button[data-v=bench]'); pg.evaluate('window.scrollTo(0, 300)'); y = pg.evaluate('scrollY'); pg.click('nav [data-theme-toggle]'); pg.wait_for_timeout(1000)
    check('Toggling leaves the scroll position alone', y > 100 and pg.evaluate('scrollY') == y, (y, pg.evaluate('scrollY'))); pg.click('nav [data-theme-toggle]'); pg.wait_for_timeout(700)
    pg.reload(); check('Remembered after reopening', bg() == B)
    for v in ['play', 'summary', 'shot', 'caddy', 'hist', 'bench']:
        pg.click(f'nav button[data-v={v}]'); a = bg(); pg.click('nav [data-theme-toggle]'); b = bg(); pg.click('nav [data-theme-toggle]'); check(f'{v}: toggle there and working', a == B and b == W and bg() == B)
    for w in (320, 375, 390, 430, 1280):
        pg.set_viewport_size({'width': w, 'height': 844}); pg.wait_for_timeout(80)
        fit = pg.evaluate("[...document.querySelectorAll('nav button')].every(b => b.scrollWidth <= b.clientWidth + 1 && b.getBoundingClientRect().right <= innerWidth + 1) && document.querySelector('nav .thm').getBoundingClientRect().height >= 42")
        check(f'{w}px: tab bar fits, no label cut', fit)
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.evaluate("""() => { const T = window.__SL_TEST, s = T.state; s.rounds = [{id: 'm', date: '2026-12-23', course: 'C', nHoles: 18, yds: Array(18).fill(400), holes: Array.from({length: 18}, () => T.newHole(4)), cur: 0, finished: false}]; s.activeId = 'm'; s.view = 'play'; s.mapOpen = true; s.map = {d: {h: []}, busy: false}; T.render() }""")
    pg.click('.hmtop [data-theme-toggle]'); check('Full-screen map has it too', bg() == W); pg.click('.hmtop [data-theme-toggle]')
    for f in ('privacy', 'terms'):
        pg.goto(U + f + '.html'); a = bg(); pg.click('[data-theme-toggle]'); b = bg(); pg.click('[data-theme-toggle]'); check(f'{f} page: same choice, own toggle', a == B and b == W)
    pg.goto(U); pg.emulate_media(color_scheme='light'); pg.click('nav [data-theme-toggle]'); pg.emulate_media(color_scheme='dark'); check('A chosen light stays light when the device goes dark', bg() == W)
    check('No page errors', not errs, errs)
    br.close()
srv.terminate()
print(f'\n{sum(results)}/{len(results)} passed'); sys.exit(0 if all(results) else 1)
